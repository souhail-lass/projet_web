"""Application Flask pour consulter les contraventions alimentaires."""

from base64 import b64encode
import csv
from datetime import datetime
from io import StringIO
import os
from pathlib import Path
from secrets import compare_digest
from xml.etree.ElementTree import Element, SubElement, tostring

from flask import Flask, Response, abort, flash, jsonify, redirect
from flask import render_template
from flask import request, session, url_for
from jsonschema import Draft202012Validator, FormatChecker
from werkzeug.security import check_password_hash, generate_password_hash
import yaml

from db import CourrielUtilisateurExistantError
from db import SurveillanceExistanteError
from db import creer_demande_inspection
from db import creer_surveillance
from db import creer_utilisateur
from db import assurer_schema_contrevenants
from db import charger_desabonnement
from db import charger_profil_utilisateur
from db import charger_utilisateur_authentification
from db import lister_etablissements
from db import lister_noms_etablissements
from db import mettre_a_jour_photo_profil
from db import modifier_contrevenant
from db import rechercher_contraventions
from db import rechercher_contraventions_par_dates
from db import rechercher_contraventions_etablissement
from db import supprimer_surveillance
from db import supprimer_contrevenant
from db import supprimer_demande_inspection
from inspection_schema import INSPECTION_SCHEMA
from scheduler import demarrer_planificateur
from utilisateur_schema import UTILISATEUR_SCHEMA

CONFIG_PATH = Path(__file__).resolve().with_name("config.yaml")
RAML_PATH = Path(__file__).resolve().parent / "raml" / "api.raml"
TYPES_RECHERCHE = {
    "nom": "Nom d'etablissement",
    "proprietaire": "Proprietaire",
    "rue": "Rue",
}


def charger_configuration():
    """Charge la configuration Flask et le chemin absolu de la BD."""
    with CONFIG_PATH.open("r", encoding="utf-8") as fichier:
        config = yaml.safe_load(fichier) or {}
    return {
        "AUTH_PASSWORD": config["auth"]["mot_de_passe"],
        "AUTH_USERNAME": config["auth"]["utilisateur"],
        "SECRET_KEY": config["flask"]["secret_key"],
        "DEBUG": bool(config["flask"].get("debug", False)),
        "DATABASE_PATH": str((CONFIG_PATH.parent /
                              config["database"]["chemin"]).resolve()),
    }


def extraire_recherche(formulaire):
    """Retourne le seul champ de recherche rempli dans le formulaire."""
    donnees = {
        cle: (formulaire.get(cle) or "").strip()
        for cle in TYPES_RECHERCHE
    }
    actives = [(cle, valeur) for cle, valeur in donnees.items() if valeur]
    if len(actives) != 1:
        message = "Remplissez exactement un champ: nom, proprietaire ou rue."
        raise ValueError(message)
    return actives[0]


def charger_contexte_resultats(args, chemin_db):
    """Valide les parametres et prepare le contexte de la page resultats."""
    type_recherche = (args.get("type") or "").strip()
    texte = (args.get("q") or "").strip()
    if type_recherche not in TYPES_RECHERCHE or not texte:
        raise ValueError("La recherche transmise est invalide.")
    resultats = rechercher_contraventions(chemin_db, type_recherche, texte)
    return {
        "q": texte,
        "type_recherche": type_recherche,
        "type_libelle": TYPES_RECHERCHE[type_recherche],
        "resultats": resultats,
    }


def valider_date_iso(valeur):
    """Valide qu'une date respecte strictement le format ISO 8601."""
    try:
        datetime.strptime(valeur, "%Y-%m-%d")
    except ValueError as exc:
        message = "Les dates doivent etre au format YYYY-MM-DD."
        raise ValueError(message) from exc


def extraire_intervalle(args):
    """Extrait et valide les dates du et au des parametres HTTP."""
    date_debut = (args.get("du") or "").strip()
    date_fin = (args.get("au") or "").strip()
    if not date_debut or not date_fin:
        raise ValueError("Les parametres du et au sont obligatoires.")
    valider_date_iso(date_debut)
    valider_date_iso(date_fin)
    if date_debut > date_fin:
        raise ValueError("La date du doit etre anterieure ou egale a au.")
    return date_debut, date_fin


def charger_documentation():
    """Charge le fichier RAML a afficher dans la page de documentation."""
    try:
        return RAML_PATH.read_text(encoding="utf-8")
    except OSError as exc:
        raise RuntimeError("La documentation RAML est introuvable.") from exc


def creer_reponse_erreur_json(message, code):
    """Construit une reponse JSON d'erreur uniforme."""
    return jsonify({"erreur": message}), code


def creer_xml_etablissements(etablissements):
    """Construit le document XML pour les etablissements agreges."""
    racine = Element("etablissements")
    for etablissement in etablissements:
        noeud = SubElement(racine, "etablissement")
        SubElement(noeud, "nom").text = etablissement["nom"]
        nombre = str(etablissement["nb_infractions"])
        SubElement(noeud, "nb_infractions").text = nombre
    xml = tostring(racine, encoding="utf-8")
    declaration = b'<?xml version="1.0" encoding="UTF-8"?>\n'
    xml = declaration + xml
    return Response(xml, mimetype="application/xml; charset=utf-8")


def creer_csv_etablissements(etablissements):
    """Construit le fichier CSV pour les etablissements agreges."""
    tampon = StringIO()
    ecrivain = csv.writer(tampon)
    ecrivain.writerow(["nom", "nb_infractions"])
    for etablissement in etablissements:
        ligne = [etablissement["nom"], etablissement["nb_infractions"]]
        ecrivain.writerow(ligne)
    contenu = tampon.getvalue().encode("utf-8")
    headers = {
        "Content-Disposition": "attachment; filename=etablissements.csv"
    }
    return Response(contenu, content_type="text/csv; charset=utf-8",
                    headers=headers)


def normaliser_chaine(valeur):
    """Retire les espaces superflus d'une chaine JSON."""
    return valeur.strip() if isinstance(valeur, str) else valeur


def normaliser_inspection(payload):
    """Normalise les chaines d'une demande d'inspection JSON."""
    if not isinstance(payload, dict):
        return payload
    return {
        champ: normaliser_chaine(valeur)
        for champ, valeur in payload.items()
    }


def normaliser_utilisateur(payload):
    """Normalise les chaines d'un profil utilisateur JSON."""
    if not isinstance(payload, dict):
        return payload
    profil = {}
    for champ, valeur in payload.items():
        if champ == "etablissements_surveilles" and isinstance(valeur, list):
            profil[champ] = [normaliser_chaine(item) for item in valeur]
            continue
        profil[champ] = normaliser_chaine(valeur)
    return profil


def creer_validateur_inspection():
    """Construit le validateur jsonschema de la demande d'inspection."""
    return Draft202012Validator(INSPECTION_SCHEMA,
                                format_checker=FormatChecker())


def creer_validateur_utilisateur():
    """Construit le validateur jsonschema du profil utilisateur."""
    return Draft202012Validator(UTILISATEUR_SCHEMA,
                                format_checker=FormatChecker())


def formater_erreurs_inspection(erreurs):
    """Transforme les erreurs jsonschema en details JSON lisibles."""
    details = []
    for erreur in erreurs:
        champ = ".".join(str(partie) for partie in erreur.path)
        message = erreur.message
        if erreur.validator == "required":
            champ = erreur.message.split("'")[1]
            message = "Ce champ est obligatoire."
        if erreur.validator == "format":
            message = "La date doit respecter le format YYYY-MM-DD."
        if erreur.validator == "minLength":
            message = "Ce champ ne peut pas etre vide."
        details.append({"champ": champ or "corps", "message": message})
    return details


def formater_erreurs_utilisateur(erreurs):
    """Transforme les erreurs jsonschema du profil utilisateur."""
    details = []
    for erreur in erreurs:
        champ = ".".join(str(partie) for partie in erreur.path)
        message = erreur.message
        if erreur.validator == "required":
            champ = erreur.message.split("'")[1]
            message = "Ce champ est obligatoire."
        elif erreur.validator == "format":
            message = "Le courriel doit etre valide."
        elif erreur.validator == "minLength" and champ == "mot_de_passe":
            message = "Le mot de passe doit contenir au moins 8 caracteres."
        elif erreur.validator == "minLength":
            message = "Ce champ ne peut pas etre vide."
        details.append({"champ": champ or "corps", "message": message})
    return details


def valider_inspection(payload):
    """Valide une demande d'inspection et retourne la version normalisee."""
    inspection = normaliser_inspection(payload)
    erreurs = sorted(VALIDATEUR_INSPECTION.iter_errors(inspection),
                     key=lambda erreur: list(erreur.path))
    if erreurs:
        raise ValueError({
            "erreur": "La demande d'inspection est invalide.",
            "details": formater_erreurs_inspection(erreurs),
        })
    return inspection


def valider_utilisateur(payload):
    """Valide un profil utilisateur et retourne la version normalisee."""
    utilisateur = normaliser_utilisateur(payload)
    erreurs = sorted(VALIDATEUR_UTILISATEUR.iter_errors(utilisateur),
                     key=lambda erreur: list(erreur.path))
    if erreurs:
        raise ValueError({
            "erreur": "Le profil utilisateur est invalide.",
            "details": formater_erreurs_utilisateur(erreurs),
        })
    return utilisateur


def dedoublonner_etablissements(noms):
    """Retire les doublons d'etablissements en preservant l'ordre."""
    uniques = []
    vus = set()
    for nom in noms:
        cle = nom.casefold()
        if cle in vus:
            continue
        vus.add(cle)
        uniques.append(nom)
    return uniques


def preparer_utilisateur(utilisateur):
    """Prepare le profil utilisateur avant sa persistance."""
    profil = dict(utilisateur)
    profil["mot_de_passe"] = generate_password_hash(profil["mot_de_passe"])
    profil["etablissements_surveilles"] = dedoublonner_etablissements(
        profil["etablissements_surveilles"]
    )
    return profil


def lire_identifiants_connexion(formulaire):
    """Extrait les identifiants soumis par le formulaire de connexion."""
    courriel = normaliser_chaine(formulaire.get("courriel") or "")
    mot_de_passe = formulaire.get("mot_de_passe") or ""
    if not courriel or not mot_de_passe:
        message = "Le courriel et le mot de passe sont obligatoires."
        raise ValueError(message)
    if not FormatChecker().conforms(courriel, "email"):
        raise ValueError("Le courriel doit etre valide.")
    return courriel, mot_de_passe


def ouvrir_session_utilisateur(utilisateur):
    """Memorise l'utilisateur authentifie dans la session Flask."""
    session.clear()
    session["utilisateur_id"] = utilisateur["id"]
    session["utilisateur_nom"] = utilisateur["nom_complet"]


def fermer_session_utilisateur():
    """Vide la session utilisateur courante."""
    session.clear()


def lire_session_utilisateur():
    """Retourne l'identifiant utilisateur stocke en session."""
    utilisateur_id = session.get("utilisateur_id")
    return utilisateur_id if isinstance(utilisateur_id, int) else None


def creer_redirection_connexion():
    """Redirige vers la page de connexion avec un message clair."""
    flash("Connexion requise pour acceder au profil.", "warning")
    return redirect(url_for("page_connexion"))


def verifier_session_api():
    """Retourne l'utilisateur connecte ou une erreur JSON 401."""
    utilisateur_id = lire_session_utilisateur()
    if utilisateur_id is None:
        return None, creer_reponse_erreur_json("Connexion requise.", 401)
    return utilisateur_id, None


def lire_parametres_desabonnement(args):
    """Extrait le token et l'etablissement d'un lien de desabonnement."""
    token = normaliser_chaine(args.get("token") or "")
    etablissement = normaliser_chaine(args.get("etablissement") or "")
    if not token or not etablissement:
        raise ValueError("Le lien de desabonnement est invalide.")
    return token, etablissement


def charger_contexte_desabonnement(args, chemin_db):
    """Charge le contexte d'un lien de desabonnement E4."""
    token, etablissement = lire_parametres_desabonnement(args)
    desabonnement = charger_desabonnement(chemin_db, token, etablissement)
    if desabonnement is None:
        raise LookupError("Le lien de desabonnement est invalide ou expire.")
    return desabonnement


def verifier_desabonnement_api(surveillance_id):
    """Valide un token E4 pour supprimer une surveillance precise."""
    try:
        contexte = charger_contexte_desabonnement(
            request.args, app.config["DATABASE_PATH"]
        )
    except ValueError:
        return None, creer_reponse_erreur_json("Connexion requise.", 401)
    except LookupError:
        return None, creer_reponse_erreur_json(
            "Le lien de desabonnement est invalide ou expire.", 404
        )
    except RuntimeError:
        return None, creer_reponse_erreur_json(
            "La lecture du desabonnement a echoue.", 500
        )
    if contexte["surveillance_id"] != surveillance_id:
        return None, creer_reponse_erreur_json(
            "Surveillance introuvable.", 404
        )
    return contexte["utilisateur_id"], None


def verifier_autorisation_surveillance(surveillance_id):
    """Autorise la suppression via session Flask ou lien E4."""
    utilisateur_id = lire_session_utilisateur()
    if utilisateur_id is not None:
        return utilisateur_id, None
    return verifier_desabonnement_api(surveillance_id)


def detecter_type_photo(contenu):
    """Detecte le type MIME d'une image JPG ou PNG."""
    if contenu.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if contenu.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    return ""


def extraire_photo_profil(fichiers):
    """Valide le fichier photo envoye depuis le formulaire HTML."""
    photo = fichiers.get("photo_profil")
    if photo is None or not photo.filename:
        raise ValueError("Choisissez une image JPG ou PNG.")
    contenu = photo.read()
    photo_type = detecter_type_photo(contenu)
    if not photo_type:
        raise ValueError("La photo doit etre au format JPG ou PNG.")
    return contenu, photo_type


def creer_source_photo(profil):
    """Transforme la photo BLOB du profil en data URI HTML."""
    contenu = profil.get("photo_profil")
    photo_type = profil.get("photo_type")
    if not contenu or not photo_type:
        return ""
    contenu_b64 = b64encode(contenu).decode("ascii")
    return f"data:{photo_type};base64,{contenu_b64}"


def extraire_initiales(nom_complet):
    """Retourne les initiales lisibles d'un nom complet."""
    morceaux = [mot[0].upper() for mot in nom_complet.split() if mot]
    if not morceaux:
        return "?"
    return "".join(morceaux[:2])


def charger_contexte_profil(utilisateur_id, chemin_db):
    """Charge et enrichit le contexte de rendu du profil HTML."""
    profil = charger_profil_utilisateur(chemin_db, utilisateur_id)
    if profil is None:
        return None
    profil["photo_source"] = creer_source_photo(profil)
    profil["initiales"] = extraire_initiales(profil["nom_complet"])
    return profil


def extraire_nom_surveillance(payload):
    """Extrait le nom d'etablissement soumis pour la surveillance."""
    if not isinstance(payload, dict):
        raise ValueError("Le corps JSON est obligatoire.")
    nom = normaliser_chaine(payload.get("nom_etablissement"))
    if not nom:
        raise ValueError("Le nom de l'etablissement est obligatoire.")
    return nom


def extraire_nom_contrevenant(payload):
    """Extrait et valide le nouveau nom transmis a l'API D3."""
    if not isinstance(payload, dict):
        raise ValueError("Le corps JSON est obligatoire.")
    nom = normaliser_chaine(payload.get("nom"))
    if not nom:
        raise ValueError("Le champ nom est obligatoire.")
    return nom


def authentification_valide(auth):
    """Valide l'authentification Basic contre config.yaml."""
    if auth is None:
        return False
    nom = auth.username or ""
    mot_de_passe = auth.password or ""
    return (
        compare_digest(nom, app.config["AUTH_USERNAME"]) and
        compare_digest(mot_de_passe, app.config["AUTH_PASSWORD"])
    )


def creer_reponse_authentification():
    """Retourne une reponse 401 avec challenge Basic Auth."""
    headers = {"WWW-Authenticate": 'Basic realm="D3 Contrevenants"'}
    return jsonify({"erreur": "Authentification requise."}), 401, headers


def verifier_authentification():
    """Interrompt la requete si l'authentification Basic est absente."""
    if authentification_valide(request.authorization):
        return None
    return creer_reponse_authentification()


app = Flask(__name__)
app.config.update(charger_configuration())
assurer_schema_contrevenants(app.config["DATABASE_PATH"])
app.json.ensure_ascii = False
VALIDATEUR_INSPECTION = creer_validateur_inspection()
VALIDATEUR_UTILISATEUR = creer_validateur_utilisateur()


@app.get("/")
def page_accueil():
    """Affiche la page d'accueil avec le formulaire de recherche."""
    return render_template("index.html", section="accueil")


@app.get("/plainte")
def page_plainte():
    """Affiche le formulaire Ajax de creation de demande d'inspection."""
    return render_template("plainte.html", section="plainte")


@app.get("/inscription")
def page_inscription():
    """Affiche le formulaire HTML de creation de compte."""
    if lire_session_utilisateur() is not None:
        return redirect(url_for("page_profil"))
    return render_template("inscription.html", section="inscription")


@app.get("/connexion")
def page_connexion():
    """Affiche le formulaire HTML de connexion."""
    if lire_session_utilisateur() is not None:
        return redirect(url_for("page_profil"))
    return render_template("connexion.html", section="connexion")


@app.post("/connexion")
def connecter_utilisateur():
    """Authentifie un utilisateur puis ouvre sa session."""
    try:
        courriel, mot_de_passe = lire_identifiants_connexion(request.form)
        utilisateur = charger_utilisateur_authentification(
            app.config["DATABASE_PATH"], courriel
        )
    except ValueError as exc:
        flash(str(exc), "danger")
        return redirect(url_for("page_connexion"))
    except RuntimeError:
        abort(500)
    if utilisateur is None:
        flash("Courriel ou mot de passe invalide.", "danger")
        return redirect(url_for("page_connexion"))
    if not check_password_hash(utilisateur["mot_de_passe"], mot_de_passe):
        flash("Courriel ou mot de passe invalide.", "danger")
        return redirect(url_for("page_connexion"))
    ouvrir_session_utilisateur(utilisateur)
    flash("Connexion reussie.", "success")
    return redirect(url_for("page_profil"))


@app.get("/profil")
def page_profil():
    """Affiche la page de profil de l'utilisateur connecte."""
    utilisateur_id = lire_session_utilisateur()
    if utilisateur_id is None:
        return creer_redirection_connexion()
    try:
        profil = charger_contexte_profil(utilisateur_id,
                                         app.config["DATABASE_PATH"])
    except RuntimeError:
        abort(500)
    if profil is None:
        fermer_session_utilisateur()
        return creer_redirection_connexion()
    return render_template("profil.html", profil=profil, section="profil")


@app.get("/desabonnement")
def page_desabonnement():
    """Affiche la page de confirmation du desabonnement E4."""
    try:
        contexte = charger_contexte_desabonnement(
            request.args, app.config["DATABASE_PATH"]
        )
        return render_template("desabonnement.html", desabonnement=contexte,
                               section="aucune")
    except ValueError as exc:
        return render_template("desabonnement.html", erreur=str(exc),
                               desabonnement=None, section="aucune"), 400
    except LookupError as exc:
        return render_template("desabonnement.html", erreur=str(exc),
                               desabonnement=None, section="aucune"), 404
    except RuntimeError:
        abort(500)


@app.post("/profil/photo")
def televerser_photo_profil():
    """Enregistre une photo de profil pour l'utilisateur connecte."""
    utilisateur_id = lire_session_utilisateur()
    if utilisateur_id is None:
        return creer_redirection_connexion()
    try:
        contenu, photo_type = extraire_photo_profil(request.files)
        succes = mettre_a_jour_photo_profil(
            app.config["DATABASE_PATH"], utilisateur_id, contenu, photo_type
        )
    except ValueError as exc:
        flash(str(exc), "danger")
        return redirect(url_for("page_profil"))
    except RuntimeError:
        flash("La mise a jour de la photo a echoue.", "danger")
        return redirect(url_for("page_profil"))
    if not succes:
        fermer_session_utilisateur()
        return creer_redirection_connexion()
    flash("Photo de profil mise a jour.", "success")
    return redirect(url_for("page_profil"))


@app.get("/deconnexion")
def deconnecter_utilisateur():
    """Ferme la session en cours puis redirige vers la connexion."""
    fermer_session_utilisateur()
    flash("Vous etes maintenant deconnecte.", "info")
    return redirect(url_for("page_connexion"))


@app.post("/recherche")
def rediriger_recherche():
    """Applique le patron POST-REDIRECT-GET pour les recherches HTML."""
    try:
        type_recherche, texte = extraire_recherche(request.form)
    except ValueError as exc:
        flash(str(exc), "danger")
        return redirect(url_for("page_accueil"))
    return redirect(url_for("page_resultats", q=texte, type=type_recherche))


@app.get("/resultats")
def page_resultats():
    """Affiche les contraventions qui correspondent a la recherche."""
    try:
        contexte = charger_contexte_resultats(request.args,
                                              app.config["DATABASE_PATH"])
    except ValueError as exc:
        flash(str(exc), "danger")
        return redirect(url_for("page_accueil"))
    except RuntimeError:
        abort(500)
    return render_template("resultats.html", section="accueil", **contexte)


@app.get("/contrevenants")
def page_contrevenants():
    """Retourne en JSON les contraventions dans un intervalle de dates."""
    try:
        date_debut, date_fin = extraire_intervalle(request.args)
        violations = rechercher_contraventions_par_dates(
            app.config["DATABASE_PATH"], date_debut, date_fin
        )
        return jsonify(violations), 200
    except ValueError as exc:
        return creer_reponse_erreur_json(str(exc), 400)
    except RuntimeError:
        return creer_reponse_erreur_json("La lecture des donnees a echoue.",
                                         500)


@app.get("/api/etablissements/noms")
def page_noms_etablissements():
    """Retourne tous les noms distincts d'etablissements en JSON."""
    try:
        noms = lister_noms_etablissements(app.config["DATABASE_PATH"])
        return jsonify(noms), 200
    except RuntimeError:
        return creer_reponse_erreur_json("La lecture des donnees a echoue.",
                                         500)


@app.get("/api/etablissements")
def page_etablissements():
    """Retourne les etablissements avec leur nombre d'infractions."""
    try:
        etablissements = lister_etablissements(app.config["DATABASE_PATH"])
        return jsonify(etablissements), 200
    except RuntimeError:
        return creer_reponse_erreur_json("La lecture des donnees a echoue.",
                                         500)


@app.get("/api/etablissements.xml")
def page_etablissements_xml():
    """Retourne les etablissements agregees au format XML UTF-8."""
    try:
        etablissements = lister_etablissements(app.config["DATABASE_PATH"])
        return creer_xml_etablissements(etablissements)
    except RuntimeError:
        return creer_reponse_erreur_json("La lecture des donnees a echoue.",
                                         500)


@app.get("/api/etablissements.csv")
def page_etablissements_csv():
    """Retourne les etablissements agreges au format CSV UTF-8."""
    try:
        etablissements = lister_etablissements(app.config["DATABASE_PATH"])
        return creer_csv_etablissements(etablissements)
    except RuntimeError:
        return creer_reponse_erreur_json("La lecture des donnees a echoue.",
                                         500)


@app.get("/api/etablissement/<path:nom>")
def page_etablissement(nom):
    """Retourne les contraventions d'un etablissement exact en JSON."""
    if not nom.strip():
        return creer_reponse_erreur_json("Le nom d'etablissement est vide.",
                                         400)
    try:
        violations = rechercher_contraventions_etablissement(
            app.config["DATABASE_PATH"], nom
        )
    except RuntimeError:
        return creer_reponse_erreur_json("La lecture des donnees a echoue.",
                                         500)
    if not violations:
        return creer_reponse_erreur_json("Etablissement introuvable.", 404)
    return jsonify(violations), 200


@app.post("/api/inspections")
def creer_inspection_api():
    """Valide puis enregistre une nouvelle demande d'inspection."""
    payload = request.get_json(silent=True)
    if payload is None:
        return creer_reponse_erreur_json("Le corps JSON est obligatoire.",
                                         400)
    try:
        inspection = valider_inspection(payload)
        resultat = creer_demande_inspection(app.config["DATABASE_PATH"],
                                            inspection)
        return jsonify(resultat), 201
    except ValueError as exc:
        return jsonify(exc.args[0]), 400
    except RuntimeError:
        return creer_reponse_erreur_json("La creation de la demande a echoue.",
                                         500)


@app.post("/api/utilisateurs")
def creer_utilisateur_api():
    """Valide puis enregistre un nouveau profil utilisateur."""
    payload = request.get_json(silent=True)
    if payload is None:
        return creer_reponse_erreur_json("Le corps JSON est obligatoire.",
                                         400)
    try:
        utilisateur = valider_utilisateur(payload)
        resultat = creer_utilisateur(app.config["DATABASE_PATH"],
                                     preparer_utilisateur(utilisateur))
        return jsonify(resultat), 201
    except ValueError as exc:
        return jsonify(exc.args[0]), 400
    except CourrielUtilisateurExistantError:
        return creer_reponse_erreur_json("Un utilisateur avec ce courriel "
                                         "existe deja.", 409)
    except RuntimeError:
        return creer_reponse_erreur_json("La creation du profil a echoue.",
                                         500)


@app.post("/api/surveillances")
def creer_surveillance_api():
    """Ajoute un etablissement a la liste de surveillance connectee."""
    utilisateur_id, reponse = verifier_session_api()
    if reponse is not None:
        return reponse
    payload = request.get_json(silent=True)
    try:
        nom = extraire_nom_surveillance(payload)
        surveillance = creer_surveillance(app.config["DATABASE_PATH"],
                                          utilisateur_id, nom)
    except ValueError as exc:
        return creer_reponse_erreur_json(str(exc), 400)
    except SurveillanceExistanteError:
        return creer_reponse_erreur_json("Cet etablissement est deja "
                                         "surveille.", 409)
    except RuntimeError:
        return creer_reponse_erreur_json("La creation de la surveillance a "
                                         "echoue.", 500)
    if surveillance is None:
        return creer_reponse_erreur_json("Etablissement introuvable.", 404)
    return jsonify(surveillance), 201


@app.delete("/api/surveillance/<int:surveillance_id>")
@app.delete("/api/surveillances/<int:surveillance_id>")
def supprimer_surveillance_api(surveillance_id):
    """Supprime une surveillance par session ou lien E4."""
    utilisateur_id, reponse = verifier_autorisation_surveillance(
        surveillance_id
    )
    if reponse is not None:
        return reponse
    try:
        supprimee = supprimer_surveillance(app.config["DATABASE_PATH"],
                                           utilisateur_id, surveillance_id)
    except RuntimeError:
        return creer_reponse_erreur_json("La suppression de la surveillance "
                                         "a echoue.", 500)
    if not supprimee:
        return creer_reponse_erreur_json("Surveillance introuvable.", 404)
    return Response(status=204)


@app.delete("/api/inspections/<int:inspection_id>")
def supprimer_inspection_api(inspection_id):
    """Supprime une demande d'inspection existante."""
    try:
        supprimee = supprimer_demande_inspection(
            app.config["DATABASE_PATH"], inspection_id
        )
    except RuntimeError:
        return creer_reponse_erreur_json("La suppression de la demande a "
                                         "echoue.", 500)
    if not supprimee:
        return creer_reponse_erreur_json("Demande d'inspection introuvable.",
                                         404)
    return Response(status=204)


@app.put("/api/contrevenants/<int:etablissement_id>")
def modifier_contrevenant_api(etablissement_id):
    """Renomme un contrevenant et ses contraventions associees."""
    reponse_auth = verifier_authentification()
    if reponse_auth is not None:
        return reponse_auth
    payload = request.get_json(silent=True)
    try:
        nouveau_nom = extraire_nom_contrevenant(payload)
        resultat = modifier_contrevenant(
            app.config["DATABASE_PATH"], etablissement_id, nouveau_nom
        )
    except ValueError as exc:
        return creer_reponse_erreur_json(str(exc), 400)
    except RuntimeError:
        return creer_reponse_erreur_json("La modification du contrevenant a "
                                         "echoue.", 500)
    if resultat is None:
        return creer_reponse_erreur_json("Contrevenant introuvable.", 404)
    return jsonify(resultat), 200


@app.delete("/api/contrevenants/<int:etablissement_id>")
def supprimer_contrevenant_api(etablissement_id):
    """Supprime un contrevenant et toutes ses contraventions."""
    reponse_auth = verifier_authentification()
    if reponse_auth is not None:
        return reponse_auth
    try:
        resultat = supprimer_contrevenant(
            app.config["DATABASE_PATH"], etablissement_id
        )
    except RuntimeError:
        return creer_reponse_erreur_json("La suppression du contrevenant a "
                                         "echoue.", 500)
    if resultat is None:
        return creer_reponse_erreur_json("Contrevenant introuvable.", 404)
    return jsonify(resultat), 200


@app.get("/doc")
def page_documentation():
    """Affiche la documentation RAML sous forme de page HTML."""
    try:
        contenu_raml = charger_documentation()
    except RuntimeError:
        abort(500)
    return render_template("doc.html", contenu_raml=contenu_raml,
                           section="doc")


@app.errorhandler(404)
def gerer_404(_erreur):
    """Affiche une page conviviale pour les URLs inconnues."""
    return render_template("erreur.html", code=404, section="aucune",
                           titre="Page introuvable",
                           message="La ressource demandee est introuvable.",
                           ), 404


@app.errorhandler(500)
def gerer_500(_erreur):
    """Affiche une page conviviale quand une erreur serveur survient."""
    return render_template("erreur.html", code=500, section="aucune",
                           titre="Erreur interne",
                           message="Une erreur est survenue cote serveur.",
                           ), 500


planificateur = None
if not app.debug or os.environ.get("WERKZEUG_RUN_MAIN") == "true":
    planificateur = demarrer_planificateur(app)
