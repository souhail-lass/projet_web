"""Importe les contraventions alimentaires depuis le CSV de Montreal."""

import csv
from email.message import EmailMessage
from io import StringIO
from pathlib import Path
import smtplib
import sqlite3
import ssl
import sys

try:
    import requests
    import yaml
except Exception as exc:
    print(f"Erreur de dependance: {exc}")
    sys.exit(1)

from db import assurer_schema_contrevenants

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


def inserer_contravention(connexion, contravention):
    """Insere une contravention dans la base de donnees."""
    requete = (
        "INSERT INTO contravention ("
        "etablissement_id, id_poursuite, business_id, date, description, "
        "adresse, date_jugement, etablissement_nom, montant, proprietaire, "
        "ville, statut, date_statut, categorie"
        ") VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)"
    )
    parametres = (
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
    connexion.execute(requete, parametres)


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
    }


def enregistrer_nouvelle_contravention(stats, contravention):
    """Met a jour les stats lorsqu'une contravention est ajoutee."""
    stats["contraventions"] += 1
    nom = contravention["etablissement_nom"]
    if nom:
        stats["noms_nouveaux"].add(nom)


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


def detecter_nouvelles_contraventions(
    connexion, derniere_importation, noms_inseres
):
    """Retourne la liste dedupliquee des etablissements a notifier."""
    if not derniere_importation:
        return []
    if noms_inseres:
        return trier_noms(noms_inseres)
    date_min = compacter_date_importation(derniere_importation)
    return lister_noms_depuis_date(connexion, date_min)


def formatter_courriel_violations(noms):
    """Construit le contenu texte du courriel de notification."""
    lignes = ["Nouvelles contraventions detectees:", ""]
    lignes.extend(f"- {nom}" for nom in noms)
    return "\n".join(lignes)


def creer_message_courriel(config_courriel, noms):
    """Cree le courriel de notification des nouvelles contraventions."""
    message = EmailMessage()
    message["From"] = config_courriel["expediteur"]
    message["To"] = config_courriel["destinataire"]
    message["Subject"] = "Nouvelles contraventions alimentaires"
    message.set_content(formatter_courriel_violations(noms))
    return message


def envoyer_courriel_violations(config_courriel, noms):
    """Envoie le courriel de notification avec STARTTLS."""
    contexte = ssl.create_default_context()
    message = creer_message_courriel(config_courriel, noms)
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


def enregistrer_importation(connexion, nb_nouvelles):
    """Insere une trace d'importation dans la table importation."""
    requete = "INSERT INTO importation (nb_nouvelles) VALUES (?)"
    connexion.execute(requete, (nb_nouvelles,))


def traiter_notifications(connexion, config_courriel, noms_nouveaux):
    """Envoie le courriel si necessaire puis trace l'importation."""
    if not noms_nouveaux:
        enregistrer_importation(connexion, 0)
        connexion.commit()
        return False
    envoyer_courriel_violations(config_courriel, noms_nouveaux)
    enregistrer_importation(connexion, len(noms_nouveaux))
    connexion.commit()
    return True


def afficher_resume(stats, noms_nouveaux, courriel_envoye):
    """Affiche un resume clair du resultat de l'importation."""
    print(f"Etablissements inseres: {stats['etablissements']}")
    print(f"Contraventions inserees: {stats['contraventions']}")
    print(f"Doublons ignores: {stats['doublons']}")
    print(f"Ignores car supprimes: {stats['supprimes']}")
    print(f"Nouveautes detectees: {len(noms_nouveaux)}")
    print(f"Courriel envoye: {'oui' if courriel_envoye else 'non'}")


def main():
    """Execute l'importation CSV vers SQLite."""
    connexion = None
    try:
        chemin_db, url_csv, config_courriel = charger_configuration()
        assurer_schema_contrevenants(chemin_db)
        contenu = telecharger_csv(url_csv)
        lignes = lire_lignes_csv(contenu)
        connexion = ouvrir_connexion(chemin_db)
        derniere_importation = charger_derniere_importation(connexion)
        stats = inserer_contraventions(connexion, lignes)
        connexion.commit()
        noms_nouveaux = detecter_nouvelles_contraventions(
            connexion, derniere_importation, stats["noms_nouveaux"]
        )
        courriel_envoye = traiter_notifications(
            connexion, config_courriel, noms_nouveaux
        )
        afficher_resume(stats, noms_nouveaux, courriel_envoye)
        return 0
    except Exception as exc:
        if connexion is not None:
            connexion.rollback()
        print(f"Erreur: {exc}")
        return 1
    finally:
        if connexion is not None:
            connexion.close()


if __name__ == "__main__":
    sys.exit(main())
