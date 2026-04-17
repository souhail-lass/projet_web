"""Importe les contraventions alimentaires depuis le CSV de Montreal."""

import csv
from email.message import EmailMessage
from io import StringIO
from pathlib import Path
from secrets import token_urlsafe
import smtplib
import sqlite3
import ssl
import sys
from urllib.parse import quote

try:
    import requests
    import yaml
except Exception as exc:
    print(f"Erreur de dependance: {exc}")
    sys.exit(1)

from db import assurer_schema_contrevenants
from db import remplacer_token_desabonnement_connexion

CONFIG_PATH = Path(__file__).resolve().with_name("config.yaml")
COLONNES_REQUISES = {
    "id_poursuite",
    "business_id",
    "date",
    "description",
    "adresse",
    "date_jugement",
    "etablissement",
    "montant",
    "proprietaire",
    "ville",
    "statut",
    "date_statut",
    "categorie",
}


def lire_base_url_application(config):
    """Charge l'URL publique optionnelle de l'application."""
    section = config.get("application") or {}
    if not isinstance(section, dict):
        raise ValueError("La configuration application est invalide.")
    valeur = section.get("base_url") or ""
    return str(valeur).strip().rstrip("/")


def charger_configuration_courriel(config):
    """Charge la configuration d'envoi de courriel."""
    try:
        section = config["email"]
        return {
            "smtp_host": section["smtp_host"],
            "smtp_port": int(section["smtp_port"]),
            "expediteur": section["expediteur"],
            "mot_de_passe": section["mot_de_passe"],
            "destinataire": section["destinataire"],
            "base_url": lire_base_url_application(config),
        }
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError("La configuration courriel est invalide.") from exc


def charger_configuration():
    """Charge la BD, le CSV et la config courriel depuis config.yaml."""
    try:
        with CONFIG_PATH.open("r", encoding="utf-8") as fichier:
            config = yaml.safe_load(fichier) or {}
        chemin_db = (
            CONFIG_PATH.parent / config["database"]["chemin"]
        ).resolve()
        url_csv = config["donnees"]["url"]
        config_courriel = charger_configuration_courriel(config)
    except (OSError, yaml.YAMLError, KeyError, TypeError, ValueError) as exc:
        raise ValueError("config.yaml est invalide ou incomplet.") from exc
    return chemin_db, url_csv, config_courriel


def telecharger_csv(url):
    """Telecharge le contenu CSV a partir de l'URL configuree."""
    try:
        reponse = requests.get(url, timeout=60)
        reponse.raise_for_status()
        return reponse.content.decode("utf-8-sig")
    except (requests.RequestException, UnicodeDecodeError) as exc:
        raise RuntimeError("Le telechargement du CSV a echoue.") from exc


def lire_lignes_csv(contenu):
    """Cree un lecteur CSV et verifie les colonnes attendues."""
    lecteur = csv.DictReader(StringIO(contenu))
    colonnes = set(lecteur.fieldnames or [])
    if not COLONNES_REQUISES.issubset(colonnes):
        message = "Le CSV ne contient pas toutes les colonnes requises."
        raise ValueError(message)
    return lecteur


def normaliser_valeur(valeur):
    """Nettoie une valeur texte et convertit les chaines vides en None."""
    texte = (valeur or "").strip()
    return texte or None


def convertir_montant(valeur):
    """Convertit le montant CSV en nombre reel ou None."""
    texte = normaliser_valeur(valeur)
    return float(texte) if texte else None


def creer_etablissement(ligne, business_id):
    """Construit un etablissement a partir d'une ligne CSV."""
    nom = normaliser_valeur(ligne.get("etablissement"))
    return {
        "nom": nom,
        "nom_source": nom,
        "business_id_reference": business_id,
        "proprietaire": normaliser_valeur(ligne.get("proprietaire")),
        "adresse": normaliser_valeur(ligne.get("adresse")),
        "ville": normaliser_valeur(ligne.get("ville")),
        "statut": normaliser_valeur(ligne.get("statut")),
        "date_statut": normaliser_valeur(ligne.get("date_statut")),
        "categorie": normaliser_valeur(ligne.get("categorie")),
    }


def creer_contravention(ligne, etablissement_id):
    """Construit une contravention a partir d'une ligne CSV."""
    return {
        "etablissement_id": etablissement_id,
        "id_poursuite": normaliser_valeur(ligne.get("id_poursuite")),
        "business_id": normaliser_valeur(ligne.get("business_id")),
        "date": normaliser_valeur(ligne.get("date")),
        "description": normaliser_valeur(ligne.get("description")),
        "adresse": normaliser_valeur(ligne.get("adresse")),
        "date_jugement": normaliser_valeur(ligne.get("date_jugement")),
        "etablissement_nom": normaliser_valeur(ligne.get("etablissement")),
        "montant": convertir_montant(ligne.get("montant")),
        "proprietaire": normaliser_valeur(ligne.get("proprietaire")),
        "ville": normaliser_valeur(ligne.get("ville")),
        "statut": normaliser_valeur(ligne.get("statut")),
        "date_statut": normaliser_valeur(ligne.get("date_statut")),
        "categorie": normaliser_valeur(ligne.get("categorie")),
    }


def creer_resume_violation(contravention):
    """Construit un resume de violation reutilisable pour les courriels."""
    return {
        "id_poursuite": contravention["id_poursuite"],
        "business_id": contravention["business_id"],
        "date": contravention["date"],
        "description": contravention["description"],
        "adresse": contravention["adresse"],
        "etablissement_nom": contravention["etablissement_nom"],
        "montant": contravention["montant"],
        "proprietaire": contravention["proprietaire"],
        "ville": contravention["ville"],
    }


def creer_resume_violation_ligne(ligne):
    """Transforme une ligne SQLite en resume de violation."""
    return {
        "id_poursuite": ligne[0],
        "business_id": ligne[1],
        "date": ligne[2],
        "description": ligne[3],
        "adresse": ligne[4],
        "etablissement_nom": ligne[5],
        "montant": ligne[6],
        "proprietaire": ligne[7],
        "ville": ligne[8],
    }


def creer_cle_etablissement(etablissement):
    """Cree une cle stable pour eviter les doublons d'etablissement."""
    nom = etablissement.get("nom_source") or etablissement["nom"]
    return (
        nom,
        etablissement["proprietaire"],
        etablissement["adresse"],
        etablissement["ville"],
        etablissement["categorie"],
    )


def creer_cle_contravention(contravention):
    """Cree une cle stable pour eviter les doublons de contravention."""
    return contravention["id_poursuite"] or (
        contravention["business_id"],
        contravention["date"],
        contravention["description"],
    )


def creer_resume_etablissement(ligne):
    """Transforme une ligne SQLite en etablissement indexe pour D3."""
    return {
        "id": ligne[0],
        "nom": ligne[1],
        "nom_source": ligne[2] or ligne[1],
        "business_id_reference": ligne[3],
        "nom_modifie": bool(ligne[4]),
        "supprime": bool(ligne[5]),
        "proprietaire": ligne[6],
        "adresse": ligne[7],
        "ville": ligne[8],
        "categorie": ligne[9],
    }


def ouvrir_connexion(chemin_db):
    """Ouvre une connexion vers la BD SQLite existante."""
    chemin = Path(chemin_db)
    if not chemin.exists():
        message = "La base de donnees configuree est introuvable."
        raise FileNotFoundError(message)
    connexion = sqlite3.connect(chemin)
    connexion.execute("PRAGMA foreign_keys = ON")
    return connexion


def charger_derniere_importation(connexion):
    """Retourne l'horodatage de la derniere importation connue."""
    requete = (
        "SELECT date_importation FROM importation "
        "ORDER BY id DESC LIMIT 1"
    )
    ligne = connexion.execute(requete).fetchone()
    return ligne[0] if ligne else None


def compacter_date_importation(date_importation):
    """Convertit une date d'importation SQLite en format compact."""
    return (date_importation or "")[:10].replace("-", "")


def charger_index_etablissements(connexion):
    """Charge les etablissements existants indexes par cle naturelle."""
    requete = (
        "SELECT id, nom, nom_source, business_id_reference, nom_modifie, "
        "supprime, proprietaire, adresse, ville, categorie "
        "FROM etablissement"
    )
    index = {}
    index_ids = {}
    for ligne in connexion.execute(requete):
        etablissement = creer_resume_etablissement(ligne)
        index[creer_cle_etablissement(etablissement)] = etablissement
        index_ids[etablissement["id"]] = etablissement
    return index, index_ids


def indexer_business_ids(index, index_ids, lignes):
    """Associe les business_id connus aux etablissements indexes."""
    for business_id, etab_id in lignes:
        etablissement = index_ids.get(etab_id)
        if business_id and etablissement:
            index[business_id] = etablissement


def charger_index_business_ids(connexion, index_ids):
    """Charge les business_id deja relies a un etablissement."""
    requete_refs = (
        "SELECT business_id_reference, id FROM etablissement "
        "WHERE business_id_reference IS NOT NULL "
        "AND business_id_reference != ''"
    )
    requete = (
        "SELECT DISTINCT business_id, etablissement_id FROM contravention "
        "WHERE business_id IS NOT NULL AND business_id != ''"
    )
    index = {}
    indexer_business_ids(index, index_ids, connexion.execute(requete_refs))
    indexer_business_ids(index, index_ids, connexion.execute(requete))
    return index


def charger_index_contraventions(connexion):
    """Charge les cles de contraventions deja presentes en BD."""
    requete = (
        "SELECT id_poursuite, business_id, date, description "
        "FROM contravention"
    )
    index = set()
    for ligne in connexion.execute(requete):
        contravention = {
            "id_poursuite": ligne[0],
            "business_id": ligne[1],
            "date": ligne[2],
            "description": ligne[3],
        }
        index.add(creer_cle_contravention(contravention))
    return index


def inserer_etablissement(connexion, etablissement):
    """Insere un etablissement et retourne son identifiant."""
    requete = (
        "INSERT INTO etablissement ("
        "nom, nom_source, business_id_reference, proprietaire, adresse, "
        "ville, statut, date_statut, categorie"
        ") VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)"
    )
    parametres = (
        etablissement["nom"],
        etablissement["nom_source"],
        etablissement["business_id_reference"],
        etablissement["proprietaire"],
        etablissement["adresse"],
        etablissement["ville"],
        etablissement["statut"],
        etablissement["date_statut"],
        etablissement["categorie"],
    )
    return connexion.execute(requete, parametres).lastrowid


def mettre_a_jour_business_id_reference(connexion, etablissement, business_id):
    """Sauvegarde un business_id de reference si l'etablissement n'en a pas."""
    if not business_id or etablissement["business_id_reference"]:
        return
    requete = "UPDATE etablissement SET business_id_reference = ? WHERE id = ?"
    connexion.execute(requete, (business_id, etablissement["id"]))
    etablissement["business_id_reference"] = business_id


def construire_parametres_contravention(contravention):
    """Construit les parametres SQL d'une contravention."""
    return (
        contravention["etablissement_id"],
        contravention["id_poursuite"],
        contravention["business_id"],
        contravention["date"],
        contravention["description"],
        contravention["adresse"],
        contravention["date_jugement"],
        contravention["etablissement_nom"],
        contravention["montant"],
        contravention["proprietaire"],
        contravention["ville"],
        contravention["statut"],
        contravention["date_statut"],
        contravention["categorie"],
    )


def inserer_contravention(connexion, contravention):
    """Insere une contravention dans la base de donnees."""
    requete = (
        "INSERT INTO contravention ("
        "etablissement_id, id_poursuite, business_id, date, description, "
        "adresse, date_jugement, etablissement_nom, montant, proprietaire, "
        "ville, statut, date_statut, categorie"
        ") VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)"
    )
    connexion.execute(requete, construire_parametres_contravention(
        contravention
    ))


def trouver_etablissement_existant(index_business, index_etabs, etablissement):
    """Retourne l'etablissement existant selon business_id ou cle naturelle."""
    business_id = etablissement["business_id_reference"]
    if business_id and business_id in index_business:
        return index_business[business_id]
    return index_etabs.get(creer_cle_etablissement(etablissement))


def indexer_nouvel_etablissement(index_business, index_etabs, etablissement):
    """Indexe un etablissement nouvellement insere."""
    index_etabs[creer_cle_etablissement(etablissement)] = etablissement
    business_id = etablissement["business_id_reference"]
    if business_id:
        index_business[business_id] = etablissement


def trouver_ou_creer_etablissement(
    connexion, etablissement, index_business, index_etabs, index_ids
):
    """Retourne un etablissement existant ou en cree un nouveau."""
    existant = trouver_etablissement_existant(index_business, index_etabs,
                                              etablissement)
    if existant is not None:
        mettre_a_jour_business_id_reference(
            connexion, existant, etablissement["business_id_reference"]
        )
        indexer_nouvel_etablissement(index_business, index_etabs, existant)
        return existant, False
    etablissement["id"] = inserer_etablissement(connexion, etablissement)
    index_ids[etablissement["id"]] = etablissement
    indexer_nouvel_etablissement(index_business, index_etabs, etablissement)
    return etablissement, True


def inserer_si_nouvelle(connexion, contravention, index_contraventions):
    """Insere la contravention si elle n'existe pas deja."""
    cle = creer_cle_contravention(contravention)
    if cle in index_contraventions:
        return False
    inserer_contravention(connexion, contravention)
    index_contraventions.add(cle)
    return True


def initialiser_stats():
    """Cree la structure de statistiques de l'importation."""
    return {
        "etablissements": 0,
        "contraventions": 0,
        "doublons": 0,
        "supprimes": 0,
        "noms_nouveaux": set(),
        "violations_nouvelles": [],
    }


def enregistrer_nouvelle_contravention(stats, contravention):
    """Met a jour les stats lorsqu'une contravention est ajoutee."""
    stats["contraventions"] += 1
    nom = contravention["etablissement_nom"]
    if nom:
        stats["noms_nouveaux"].add(nom)
    stats["violations_nouvelles"].append(creer_resume_violation(contravention))


def enregistrer_etablissement_supprime(stats):
    """Compte une ligne CSV ignoree car l'etablissement est supprime."""
    stats["supprimes"] += 1


def adapter_nom_contravention(contravention, etablissement):
    """Conserve le nom modifie lors des imports ulterieurs."""
    if etablissement.get("nom_modifie"):
        contravention["etablissement_nom"] = etablissement["nom"]


def inserer_contraventions(connexion, lignes):
    """Insere les etablissements et contraventions du CSV."""
    stats = initialiser_stats()
    index_etabs, index_ids = charger_index_etablissements(connexion)
    index_business = charger_index_business_ids(connexion, index_ids)
    index_contraventions = charger_index_contraventions(connexion)
    for ligne in lignes:
        business_id = normaliser_valeur(ligne.get("business_id"))
        etablissement = creer_etablissement(ligne, business_id)
        etablissement_ref, cree = trouver_ou_creer_etablissement(
            connexion, etablissement, index_business, index_etabs, index_ids
        )
        stats["etablissements"] += int(cree)
        if etablissement_ref.get("supprime"):
            enregistrer_etablissement_supprime(stats)
            continue
        contravention = creer_contravention(ligne, etablissement_ref["id"])
        adapter_nom_contravention(contravention, etablissement_ref)
        if inserer_si_nouvelle(connexion, contravention, index_contraventions):
            enregistrer_nouvelle_contravention(stats, contravention)
        else:
            stats["doublons"] += 1
    return stats


def lister_noms_depuis_date(connexion, date_min):
    """Retourne les etablissements ayant des dates apres l'import precedent."""
    requete = (
        "SELECT DISTINCT etablissement_nom FROM contravention "
        "WHERE etablissement_nom IS NOT NULL AND etablissement_nom != '' "
        "AND date >= ? ORDER BY etablissement_nom COLLATE NOCASE"
    )
    lignes = connexion.execute(requete, (date_min,))
    return [ligne[0] for ligne in lignes]


def trier_noms(noms):
    """Trie une collection de noms sans doublon."""
    return sorted(set(noms), key=str.casefold)


def lister_violations_depuis_date(connexion, date_min):
    """Retourne les violations detectees depuis la derniere importation."""
    requete = (
        "SELECT id_poursuite, business_id, date, description, adresse, "
        "etablissement_nom, montant, proprietaire, ville "
        "FROM contravention WHERE etablissement_nom IS NOT NULL "
        "AND etablissement_nom != '' AND date >= ? "
        "ORDER BY etablissement_nom COLLATE NOCASE, date DESC"
    )
    lignes = connexion.execute(requete, (date_min,))
    return [creer_resume_violation_ligne(ligne) for ligne in lignes]


def dedoublonner_violations(violations):
    """Retire les doublons de violation en conservant l'ordre."""
    uniques = []
    cles = set()
    for violation in violations:
        cle = creer_cle_contravention(violation)
        if cle in cles:
            continue
        cles.add(cle)
        uniques.append(violation)
    return uniques


def detecter_nouvelles_contraventions(
    connexion, derniere_importation, noms_inseres
):
    """Retourne la liste dedupliquee des etablissements a notifier."""
    if not derniere_importation:
        return []
    date_min = compacter_date_importation(derniere_importation)
    noms = list(noms_inseres) + lister_noms_depuis_date(connexion, date_min)
    return trier_noms(noms)


def detecter_violations_nouvelles(
    connexion, derniere_importation, violations_inseres
):
    """Retourne les violations detaillees a notifier."""
    if not derniere_importation:
        return []
    date_min = compacter_date_importation(derniere_importation)
    violations = list(violations_inseres)
    violations.extend(lister_violations_depuis_date(connexion, date_min))
    return dedoublonner_violations(violations)


def formatter_courriel_violations(noms):
    """Construit le contenu texte du courriel de notification."""
    lignes = ["Nouvelles contraventions detectees:", ""]
    lignes.extend(f"- {nom}" for nom in noms)
    return "\n".join(lignes)


def formater_montant_violation(montant):
    """Retourne un montant lisible pour les courriels."""
    if montant is None:
        return "Non precise"
    return f"{montant:.2f} $"


def formatter_detail_violation(violation):
    """Construit un bloc lisible pour une violation precise."""
    lignes = [
        f"Etablissement: {violation['etablissement_nom']}",
        f"Date: {violation['date'] or 'Non precisee'}",
        f"Description: {violation['description'] or 'Non precisee'}",
        f"Adresse: {violation['adresse'] or 'Non precisee'}",
        f"Ville: {violation['ville'] or 'Non precisee'}",
        f"Montant: {formater_montant_violation(violation['montant'])}",
    ]
    if violation["id_poursuite"]:
        lignes.append(f"Poursuite: {violation['id_poursuite']}")
    return "\n".join(lignes)


def construire_path_desabonnement(token, nom_etablissement):
    """Construit le chemin E4 de desabonnement pour un etablissement."""
    nom_encode = quote(nom_etablissement, safe="")
    return f"/desabonnement?token={token}&etablissement={nom_encode}"


def creer_lien_desabonnement(base_url, token, nom_etablissement):
    """Construit le lien E4 complet de desabonnement."""
    chemin = construire_path_desabonnement(token, nom_etablissement)
    return f"{base_url}{chemin}" if base_url else chemin


def lister_etablissements_notification(violations):
    """Retourne les etablissements uniques d'une notification E3/E4."""
    noms = []
    vus = set()
    for violation in violations:
        nom = violation["etablissement_nom"]
        if nom in vus:
            continue
        vus.add(nom)
        noms.append(nom)
    return noms


def formatter_liens_desabonnement(liens_desabonnement):
    """Construit la section texte listant les liens E4."""
    lignes = ["Liens de desabonnement:", ""]
    for nom, lien in liens_desabonnement.items():
        lignes.append(f"- {nom}: {lien}")
    return "\n".join(lignes)


def formatter_courriel_surveillance(
    nom_complet, violations, liens_desabonnement
):
    """Construit le texte du courriel pour un utilisateur surveillant."""
    appel = f"Bonjour {nom_complet}," if nom_complet else "Bonjour,"
    lignes = [appel, "", "De nouvelles contraventions ont ete detectees:", ""]
    for violation in violations:
        lignes.append(formatter_detail_violation(violation))
        lignes.append("")
    lignes.append(formatter_liens_desabonnement(liens_desabonnement))
    return "\n".join(lignes).strip()


def creer_message_courriel(config_courriel, destinataire, sujet, contenu):
    """Cree un message de courriel pret a etre envoye."""
    message = EmailMessage()
    message["From"] = config_courriel["expediteur"]
    message["To"] = destinataire
    message["Subject"] = sujet
    message.set_content(contenu)
    return message


def envoyer_message_courriel(config_courriel, message):
    """Envoie un message de courriel avec STARTTLS."""
    contexte = ssl.create_default_context()
    try:
        with smtplib.SMTP(
            config_courriel["smtp_host"], config_courriel["smtp_port"], 30
        ) as serveur:
            serveur.ehlo()
            serveur.starttls(context=contexte)
            serveur.ehlo()
            serveur.login(config_courriel["expediteur"],
                          config_courriel["mot_de_passe"])
            serveur.send_message(message)
    except (smtplib.SMTPException, OSError) as exc:
        raise RuntimeError(f"L'envoi du courriel a echoue: {exc}") from exc


def envoyer_courriel_violations(config_courriel, noms):
    """Envoie le courriel B1 listant les etablissements detectes."""
    message = creer_message_courriel(
        config_courriel,
        config_courriel["destinataire"],
        "Nouvelles contraventions alimentaires",
        formatter_courriel_violations(noms),
    )
    envoyer_message_courriel(config_courriel, message)


def envoyer_courriel_surveillance(config_courriel, destinataire, notification):
    """Envoie un courriel E3 a un utilisateur surveillant."""
    message = creer_message_courriel(
        config_courriel,
        destinataire,
        "Alerte surveillance - nouvelles contraventions",
        formatter_courriel_surveillance(
            notification["nom_complet"],
            notification["violations"],
            notification["liens_desabonnement"],
        ),
    )
    envoyer_message_courriel(config_courriel, message)


def journaliser_erreur_courriel(message):
    """Affiche un avertissement sans interrompre l'importation."""
    print(f"Avertissement courriel: {message}")


def charger_destinataires_surveillance(connexion, etablissement_nom):
    """Retourne les utilisateurs surveillant un etablissement exact."""
    requete = (
        "SELECT DISTINCT utilisateur.id, utilisateur.courriel, "
        "utilisateur.nom_complet "
        "FROM surveillance JOIN utilisateur ON utilisateur.id = "
        "surveillance.utilisateur_id WHERE surveillance.nom_etablissement = ? "
        "COLLATE NOCASE AND utilisateur.courriel IS NOT NULL "
        "AND utilisateur.courriel != '' "
        "ORDER BY utilisateur.courriel COLLATE NOCASE"
    )
    lignes = connexion.execute(requete, (etablissement_nom,))
    return [
        {
            "utilisateur_id": ligne[0],
            "courriel": ligne[1],
            "nom_complet": ligne[2],
        }
        for ligne in lignes
    ]


def ajouter_notification_utilisateurs(notifications, destinataires, violation):
    """Associe une violation a chaque utilisateur concerne."""
    for destinataire in destinataires:
        courriel = destinataire["courriel"]
        entree = notifications.setdefault(courriel, {
            "utilisateur_id": destinataire["utilisateur_id"],
            "nom_complet": destinataire["nom_complet"],
            "violations": [],
        })
        entree["violations"].append(violation)


def grouper_notifications_surveillance(connexion, violations_nouvelles):
    """Regroupe les violations a notifier par utilisateur."""
    notifications = {}
    for violation in violations_nouvelles:
        destinataires = charger_destinataires_surveillance(
            connexion, violation["etablissement_nom"]
        )
        ajouter_notification_utilisateurs(
            notifications, destinataires, violation
        )
    return notifications


def tenter_envoi_courriel_violations(config_courriel, noms_nouveaux):
    """Tente l'envoi B1 sans bloquer l'importation en cas d'erreur."""
    try:
        envoyer_courriel_violations(config_courriel, noms_nouveaux)
        return True
    except RuntimeError as exc:
        journaliser_erreur_courriel(str(exc))
        return False


def tenter_envoi_courriel_surveillance(
    config_courriel, courriel, notification
):
    """Tente l'envoi E3 a un utilisateur sans interrompre l'importation."""
    try:
        envoyer_courriel_surveillance(config_courriel, courriel, notification)
        return True
    except RuntimeError as exc:
        journaliser_erreur_courriel(str(exc))
        return False


def creer_liens_desabonnement(
    connexion, config_courriel, utilisateur_id, violations
):
    """Genere les liens E4 d'un utilisateur et les persiste en base."""
    liens = {}
    for nom in lister_etablissements_notification(violations):
        token = token_urlsafe(24)
        remplacer_token_desabonnement_connexion(
            connexion, token, utilisateur_id, nom
        )
        liens[nom] = creer_lien_desabonnement(
            config_courriel["base_url"], token, nom
        )
    return liens


def preparer_notification_surveillance(
    connexion, config_courriel, notification
):
    """Ajoute les liens E4 au lot de violations a envoyer."""
    liens = creer_liens_desabonnement(
        connexion, config_courriel, notification["utilisateur_id"],
        notification["violations"]
    )
    notification["liens_desabonnement"] = liens
    return notification


def notifier_surveillance_utilisateurs(
    connexion, config_courriel, violations_nouvelles
):
    """Envoie les alertes E3 a chaque utilisateur concerne."""
    succes = 0
    notifications = grouper_notifications_surveillance(
        connexion, violations_nouvelles
    )
    for courriel, notification in notifications.items():
        notification = preparer_notification_surveillance(
            connexion, config_courriel, notification
        )
        connexion.commit()
        succes += int(tenter_envoi_courriel_surveillance(
            config_courriel, courriel, notification
        ))
    return succes


def enregistrer_importation(connexion, nb_nouvelles):
    """Insere une trace d'importation dans la table importation."""
    requete = "INSERT INTO importation (nb_nouvelles) VALUES (?)"
    connexion.execute(requete, (nb_nouvelles,))


def traiter_notifications(
    connexion, config_courriel, noms_nouveaux, violations_nouvelles
):
    """Envoie les courriels B1/E3 puis trace l'importation."""
    emails_envoyes = 0
    if not noms_nouveaux:
        enregistrer_importation(connexion, 0)
        connexion.commit()
        return False
    emails_envoyes += int(tenter_envoi_courriel_violations(
        config_courriel, noms_nouveaux
    ))
    emails_envoyes += notifier_surveillance_utilisateurs(
        connexion, config_courriel, violations_nouvelles
    )
    enregistrer_importation(connexion, len(noms_nouveaux))
    connexion.commit()
    return emails_envoyes > 0


def afficher_resume(stats, noms_nouveaux, courriel_envoye):
    """Affiche un resume clair du resultat de l'importation."""
    print(f"Etablissements inseres: {stats['etablissements']}")
    print(f"Contraventions inserees: {stats['contraventions']}")
    print(f"Doublons ignores: {stats['doublons']}")
    print(f"Ignores car supprimes: {stats['supprimes']}")
    print(f"Nouveautes detectees: {len(noms_nouveaux)}")
    print(f"Courriel envoye: {'oui' if courriel_envoye else 'non'}")


def executer_importation(chemin_db, url_csv, config_courriel):
    """Execute l'importation complete et retourne son bilan."""
    contenu = telecharger_csv(url_csv)
    lignes = lire_lignes_csv(contenu)
    connexion = ouvrir_connexion(chemin_db)
    try:
        derniere_importation = charger_derniere_importation(connexion)
        stats = inserer_contraventions(connexion, lignes)
        connexion.commit()
        noms_nouveaux = detecter_nouvelles_contraventions(
            connexion, derniere_importation, stats["noms_nouveaux"]
        )
        violations_nouvelles = detecter_violations_nouvelles(
            connexion, derniere_importation, stats["violations_nouvelles"]
        )
        courriel_envoye = traiter_notifications(
            connexion, config_courriel, noms_nouveaux, violations_nouvelles
        )
        return stats, noms_nouveaux, courriel_envoye
    except Exception:
        connexion.rollback()
        raise
    finally:
        connexion.close()


def main():
    """Execute l'importation CSV vers SQLite."""
    try:
        chemin_db, url_csv, config_courriel = charger_configuration()
        assurer_schema_contrevenants(chemin_db)
        stats, noms_nouveaux, courriel_envoye = executer_importation(
            chemin_db, url_csv, config_courriel
        )
        afficher_resume(stats, noms_nouveaux, courriel_envoye)
        return 0
    except Exception as exc:
        print(f"Erreur: {exc}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
