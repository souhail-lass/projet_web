"""Application Flask pour consulter les contraventions alimentaires."""

import csv
from datetime import datetime
from io import StringIO
import os
from pathlib import Path
from secrets import compare_digest
from xml.etree.ElementTree import Element, SubElement, tostring

from flask import Flask, Response, abort, flash, jsonify, redirect
from flask import render_template
from flask import request, url_for
from jsonschema import Draft202012Validator, FormatChecker
import yaml

from db import creer_demande_inspection
from db import assurer_schema_contrevenants
from db import lister_etablissements
from db import lister_noms_etablissements
from db import modifier_contrevenant
from db import rechercher_contraventions
from db import rechercher_contraventions_par_dates
from db import rechercher_contraventions_etablissement
from db import supprimer_contrevenant
from db import supprimer_demande_inspection
from inspection_schema import INSPECTION_SCHEMA
from scheduler import demarrer_planificateur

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


def creer_validateur_inspection():
    """Construit le validateur jsonschema de la demande d'inspection."""
    return Draft202012Validator(INSPECTION_SCHEMA,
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


@app.get("/")
def page_accueil():
    """Affiche la page d'accueil avec le formulaire de recherche."""
    return render_template("index.html", section="accueil")


@app.get("/plainte")
def page_plainte():
    """Affiche le formulaire Ajax de creation de demande d'inspection."""
    return render_template("plainte.html", section="plainte")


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
