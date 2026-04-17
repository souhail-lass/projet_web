"""Acces aux donnees SQLite pour les contraventions alimentaires."""

import sqlite3


class CourrielUtilisateurExistantError(Exception):
    """Signale qu'un courriel utilisateur existe deja."""


class SurveillanceExistanteError(Exception):
    """Signale qu'un etablissement est deja surveille."""


CHAMPS_RECHERCHE = {
    "nom": "etablissement_nom",
    "proprietaire": "proprietaire",
    "rue": "adresse",
}
CHAMPS_DATE = ("date", "date_jugement", "date_statut")
CHAMPS_VIOLATION = (
    "id",
    "etablissement_id",
    "id_poursuite",
    "business_id",
    "date",
    "description",
    "adresse",
    "date_jugement",
    "etablissement_nom",
    "montant",
    "proprietaire",
    "ville",
    "statut",
    "date_statut",
    "categorie",
)
CHAMPS_INSPECTION = (
    "id",
    "nom_etablissement",
    "adresse",
    "ville",
    "date_visite",
    "nom_client",
    "prenom_client",
    "description",
    "date_creation",
)
CHAMPS_CONTREVENANT = (
    "id",
    "nom",
    "nom_source",
    "business_id_reference",
    "nom_modifie",
    "supprime",
)
CHAMPS_UTILISATEUR = (
    "id",
    "nom_complet",
    "courriel",
    "date_creation",
)
CHAMPS_UTILISATEUR_AUTH = (
    "id",
    "nom_complet",
    "courriel",
    "mot_de_passe",
)
CHAMPS_PROFIL_UTILISATEUR = (
    "id",
    "nom_complet",
    "courriel",
    "date_creation",
    "photo_profil",
    "photo_type",
)
CHAMPS_SURVEILLANCE = (
    "id",
    "nom_etablissement",
)
CHAMPS_DESABONNEMENT = (
    "token",
    "utilisateur_id",
    "nom_etablissement",
    "surveillance_id",
    "nom_complet",
)
COLONNES_SQL = ", ".join(CHAMPS_VIOLATION)
COLONNES_INSPECTION_SQL = ", ".join(CHAMPS_INSPECTION)
COLONNES_CONTREVENANT_SQL = ", ".join(CHAMPS_CONTREVENANT)
COLONNES_UTILISATEUR_SQL = ", ".join(CHAMPS_UTILISATEUR)
COLONNES_UTILISATEUR_AUTH_SQL = ", ".join(CHAMPS_UTILISATEUR_AUTH)
COLONNES_PROFIL_UTILISATEUR_SQL = ", ".join(CHAMPS_PROFIL_UTILISATEUR)
COLONNES_SURVEILLANCE_SQL = ", ".join(CHAMPS_SURVEILLANCE)
TRI_SQL = " ORDER BY date DESC, etablissement_nom COLLATE NOCASE"


def ouvrir_connexion(chemin_db):
    """Ouvre une connexion SQLite et active les cles etrangeres."""
    try:
        connexion = sqlite3.connect(chemin_db)
    except sqlite3.Error as exc:
        message = "La connexion a la base de donnees a echoue."
        raise RuntimeError(message) from exc
    connexion.row_factory = sqlite3.Row
    connexion.execute("PRAGMA foreign_keys = ON")
    return connexion


def construire_requete_recherche(type_recherche):
    """Construit la requete SQL pour une recherche textuelle."""
    colonne = CHAMPS_RECHERCHE.get(type_recherche)
    if colonne is None:
        raise ValueError("Le type de recherche est invalide.")
    return (
        f"SELECT {COLONNES_SQL} FROM contravention "
        f"WHERE {colonne} LIKE ? COLLATE NOCASE{TRI_SQL}"
    )


def construire_requete_intervalle():
    """Construit la requete SQL pour une recherche par dates."""
    return (
        f"SELECT {COLONNES_SQL} FROM contravention "
        f"WHERE date BETWEEN ? AND ?{TRI_SQL}"
    )


def construire_requete_etablissement():
    """Construit la requete SQL pour un etablissement exact."""
    return (
        f"SELECT {COLONNES_SQL} FROM contravention "
        f"WHERE etablissement_nom = ? COLLATE NOCASE{TRI_SQL}"
    )


def construire_requete_noms():
    """Construit la requete SQL listant les noms d'etablissements."""
    return (
        "SELECT DISTINCT etablissement_nom FROM contravention "
        "WHERE etablissement_nom IS NOT NULL AND etablissement_nom != '' "
        "ORDER BY etablissement_nom COLLATE NOCASE"
    )


def construire_requete_etablissements():
    """Construit la requete SQL comptant les infractions par etablissement."""
    return (
        "SELECT etablissement_nom AS nom, COUNT(*) AS nb_infractions "
        "FROM contravention WHERE etablissement_nom IS NOT NULL "
        "AND etablissement_nom != '' GROUP BY etablissement_nom "
        "ORDER BY nb_infractions DESC, etablissement_nom COLLATE NOCASE"
    )


def construire_requete_insertion_inspection():
    """Construit la requete SQL d'insertion d'une demande d'inspection."""
    return (
        "INSERT INTO demande_inspection ("
        "nom_etablissement, adresse, ville, date_visite, nom_client, "
        "prenom_client, description"
        ") VALUES (?, ?, ?, ?, ?, ?, ?)"
    )


def construire_requete_inspection():
    """Construit la requete SQL chargeant une demande d'inspection."""
    return (
        f"SELECT {COLONNES_INSPECTION_SQL} FROM demande_inspection "
        "WHERE id = ?"
    )


def construire_requete_suppression_inspection():
    """Construit la requete SQL supprimant une demande d'inspection."""
    return "DELETE FROM demande_inspection WHERE id = ?"


def construire_requete_insertion_utilisateur():
    """Construit la requete SQL d'insertion d'un profil utilisateur."""
    return (
        "INSERT INTO utilisateur (nom_complet, courriel, mot_de_passe) "
        "VALUES (?, ?, ?)"
    )


def construire_requete_insertion_surveillance():
    """Construit la requete SQL d'insertion d'une surveillance."""
    return (
        "INSERT INTO surveillance (utilisateur_id, nom_etablissement) "
        "VALUES (?, ?)"
    )


def construire_requete_utilisateur():
    """Construit la requete SQL chargeant un profil utilisateur."""
    return f"SELECT {COLONNES_UTILISATEUR_SQL} FROM utilisateur WHERE id = ?"


def construire_requete_utilisateur_auth():
    """Construit la requete SQL d'authentification utilisateur."""
    return (
        "SELECT "
        f"{COLONNES_UTILISATEUR_AUTH_SQL} FROM utilisateur WHERE courriel = ?"
    )


def construire_requete_profil_utilisateur():
    """Construit la requete SQL chargeant un profil complet."""
    return (
        "SELECT "
        f"{COLONNES_PROFIL_UTILISATEUR_SQL} FROM utilisateur WHERE id = ?"
    )


def construire_requete_surveillances():
    """Construit la requete SQL listant les etablissements surveilles."""
    return (
        "SELECT nom_etablissement FROM surveillance WHERE utilisateur_id = ? "
        "ORDER BY id"
    )


def construire_requete_surveillances_detail():
    """Construit la requete SQL listant les surveillances detaillees."""
    return (
        "SELECT "
        f"{COLONNES_SURVEILLANCE_SQL} FROM surveillance "
        "WHERE utilisateur_id = ? ORDER BY nom_etablissement COLLATE NOCASE"
    )


def construire_requete_nom_etablissement():
    """Construit la requete SQL cherchant un etablissement exact."""
    return (
        "SELECT DISTINCT etablissement_nom FROM contravention "
        "WHERE etablissement_nom = ? COLLATE NOCASE LIMIT 1"
    )


def construire_requete_mise_a_jour_photo():
    """Construit la requete SQL mettant a jour la photo de profil."""
    return (
        "UPDATE utilisateur SET photo_profil = ?, photo_type = ? "
        "WHERE id = ?"
    )


def construire_requete_suppression_surveillance():
    """Construit la requete SQL supprimant une surveillance utilisateur."""
    return "DELETE FROM surveillance WHERE id = ? AND utilisateur_id = ?"


def construire_requete_insertion_token_desabonnement():
    """Construit la requete SQL d'insertion d'un token E4."""
    return (
        "INSERT INTO token_desabonnement (token, utilisateur_id, "
        "nom_etablissement) VALUES (?, ?, ?)"
    )


def construire_requete_suppression_tokens_desabonnement():
    """Construit la requete SQL supprimant les tokens E4 obsoletes."""
    return (
        "DELETE FROM token_desabonnement WHERE utilisateur_id = ? "
        "AND nom_etablissement = ?"
    )


def construire_requete_desabonnement():
    """Construit la requete SQL chargeant le contexte d'un desabonnement."""
    return (
        "SELECT token_desabonnement.token, "
        "token_desabonnement.utilisateur_id, "
        "token_desabonnement.nom_etablissement, "
        "surveillance.id AS surveillance_id, utilisateur.nom_complet "
        "FROM token_desabonnement JOIN utilisateur ON utilisateur.id = "
        "token_desabonnement.utilisateur_id LEFT JOIN surveillance ON "
        "surveillance.utilisateur_id = token_desabonnement.utilisateur_id "
        "AND surveillance.nom_etablissement = "
        "token_desabonnement.nom_etablissement COLLATE NOCASE WHERE "
        "token_desabonnement.token = ? AND "
        "token_desabonnement.nom_etablissement = ? COLLATE NOCASE"
    )


def construire_requete_contrevenant():
    """Construit la requete SQL chargeant un contrevenant actif."""
    return (
        f"SELECT {COLONNES_CONTREVENANT_SQL} FROM etablissement "
        "WHERE id = ? AND supprime = 0"
    )


def construire_requete_compter_contraventions():
    """Construit la requete SQL comptant les contraventions d'un etab."""
    return (
        "SELECT COUNT(*) AS total FROM contravention "
        "WHERE etablissement_id = ?"
    )


def construire_requete_modifier_nom_contrevenant():
    """Construit la requete SQL renommant un contrevenant."""
    return (
        "UPDATE etablissement SET nom = ?, nom_modifie = 1, supprime = 0 "
        "WHERE id = ?"
    )


def construire_requete_modifier_nom_contraventions():
    """Construit la requete SQL renommant les contraventions liees."""
    return (
        "UPDATE contravention SET etablissement_nom = ? "
        "WHERE etablissement_id = ?"
    )


def construire_requete_supprimer_contraventions():
    """Construit la requete SQL supprimant les contraventions liees."""
    return "DELETE FROM contravention WHERE etablissement_id = ?"


def construire_requete_marquer_contrevenant_supprime():
    """Construit la requete SQL marquant un contrevenant supprime."""
    return "UPDATE etablissement SET supprime = 1 WHERE id = ?"


def executer_requete(connexion, requete, parametres):
    """Execute une requete SQL et retourne toutes les lignes."""
    try:
        curseur = connexion.execute(requete, parametres)
        return curseur.fetchall()
    except sqlite3.Error as exc:
        message = "La lecture des contraventions a echoue."
        raise RuntimeError(message) from exc


def lister_colonnes_table(connexion, table):
    """Retourne les colonnes existantes d'une table SQLite."""
    requete = f"PRAGMA table_info({table})"
    return {ligne["name"] for ligne in connexion.execute(requete)}


def ajouter_colonne_etablissement(connexion, colonnes, nom, definition):
    """Ajoute une colonne D3 si elle est absente de la table etablissement."""
    if nom in colonnes:
        return
    requete = f"ALTER TABLE etablissement ADD COLUMN {nom} {definition}"
    try:
        connexion.execute(requete)
    except sqlite3.Error as exc:
        raise RuntimeError("La migration D3 a echoue.") from exc
    colonnes.add(nom)


def assurer_colonnes_contrevenants(connexion):
    """Ajoute les colonnes requises pour la persistance D3."""
    colonnes = lister_colonnes_table(connexion, "etablissement")
    ajouter_colonne_etablissement(connexion, colonnes, "nom_source", "TEXT")
    ajouter_colonne_etablissement(connexion, colonnes,
                                  "business_id_reference", "TEXT")
    ajouter_colonne_etablissement(connexion, colonnes,
                                  "nom_modifie", "INTEGER NOT NULL DEFAULT 0")
    ajouter_colonne_etablissement(connexion, colonnes,
                                  "supprime", "INTEGER NOT NULL DEFAULT 0")


def initialiser_nom_source(connexion):
    """Recopie le nom actuel vers nom_source lorsqu'il manque."""
    requete = (
        "UPDATE etablissement SET nom_source = nom "
        "WHERE nom_source IS NULL OR nom_source = ''"
    )
    connexion.execute(requete)


def initialiser_business_id_reference(connexion):
    """Backfill le business_id de reference a partir des contraventions."""
    requete = (
        "UPDATE etablissement SET business_id_reference = ("
        "SELECT business_id FROM contravention "
        "WHERE etablissement_id = etablissement.id "
        "AND business_id IS NOT NULL AND business_id != '' LIMIT 1"
        ") WHERE business_id_reference IS NULL OR business_id_reference = ''"
    )
    connexion.execute(requete)


def creer_indexs_contrevenants(connexion):
    """Cree les index D3 si la base n'est pas encore migree."""
    connexion.execute(
        "CREATE INDEX IF NOT EXISTS idx_etab_business_ref "
        "ON etablissement(business_id_reference)"
    )
    connexion.execute(
        "CREATE INDEX IF NOT EXISTS idx_etab_supprime "
        "ON etablissement(supprime)"
    )


def creer_table_tokens_desabonnement(connexion):
    """Cree la table E4 des tokens de desabonnement si absente."""
    connexion.execute(
        "CREATE TABLE IF NOT EXISTS token_desabonnement ("
        "id INTEGER PRIMARY KEY AUTOINCREMENT, "
        "token TEXT NOT NULL UNIQUE, "
        "utilisateur_id INTEGER NOT NULL, "
        "nom_etablissement TEXT NOT NULL, "
        "date_creation TEXT NOT NULL DEFAULT (datetime('now')), "
        "FOREIGN KEY (utilisateur_id) REFERENCES utilisateur(id) "
        "ON DELETE CASCADE, UNIQUE(utilisateur_id, nom_etablissement))"
    )


def creer_indexs_tokens_desabonnement(connexion):
    """Cree les index E4 si la base n'est pas encore migree."""
    connexion.execute(
        "CREATE INDEX IF NOT EXISTS idx_token_desabonnement_token "
        "ON token_desabonnement(token)"
    )


def assurer_schema_contrevenants(chemin_db):
    """Applique les migrations applicatives requises sur la base."""
    connexion = ouvrir_connexion(chemin_db)
    try:
        assurer_colonnes_contrevenants(connexion)
        initialiser_nom_source(connexion)
        initialiser_business_id_reference(connexion)
        creer_indexs_contrevenants(connexion)
        creer_table_tokens_desabonnement(connexion)
        creer_indexs_tokens_desabonnement(connexion)
        connexion.commit()
    except RuntimeError as exc:
        connexion.rollback()
        raise RuntimeError("La migration D3 a echoue.") from exc
    finally:
        connexion.close()


def compacter_date(date_iso):
    """Convertit une date ISO vers le format compact SQLite."""
    return date_iso.replace("-", "")


def formater_date(valeur):
    """Convertit une date compacte vers le format ISO."""
    if valeur and len(valeur) == 8 and valeur.isdigit():
        return f"{valeur[:4]}-{valeur[4:6]}-{valeur[6:]}"
    return valeur


def convertir_violation(ligne):
    """Transforme une ligne SQLite en dictionnaire serialisable."""
    violation = {champ: ligne[champ] for champ in CHAMPS_VIOLATION}
    for champ in CHAMPS_DATE:
        violation[champ] = formater_date(violation[champ])
    return violation


def convertir_violations(lignes):
    """Transforme plusieurs lignes SQLite en dictionnaires."""
    return [convertir_violation(ligne) for ligne in lignes]


def convertir_noms(lignes):
    """Transforme des lignes SQLite en liste simple de noms."""
    return [ligne["etablissement_nom"] for ligne in lignes]


def convertir_etablissements(lignes):
    """Transforme des lignes SQLite en etablissements agreges."""
    return [
        {"nom": ligne["nom"], "nb_infractions": ligne["nb_infractions"]}
        for ligne in lignes
    ]


def convertir_inspection(ligne):
    """Transforme une ligne SQLite en demande d'inspection serialisable."""
    return {champ: ligne[champ] for champ in CHAMPS_INSPECTION}


def convertir_contrevenant(ligne):
    """Transforme une ligne SQLite en contrevenant serialisable."""
    return {champ: ligne[champ] for champ in CHAMPS_CONTREVENANT}


def convertir_utilisateur(ligne, etablissements):
    """Transforme une ligne SQLite en profil utilisateur serialisable."""
    utilisateur = {champ: ligne[champ] for champ in CHAMPS_UTILISATEUR}
    utilisateur["etablissements_surveilles"] = etablissements
    return utilisateur


def convertir_surveillance(ligne):
    """Transforme une ligne SQLite en surveillance serialisable."""
    return {champ: ligne[champ] for champ in CHAMPS_SURVEILLANCE}


def convertir_surveillances(lignes):
    """Transforme plusieurs lignes SQLite en surveillances detaillees."""
    return [convertir_surveillance(ligne) for ligne in lignes]


def convertir_utilisateur_auth(ligne):
    """Transforme une ligne SQLite en utilisateur d'authentification."""
    return {champ: ligne[champ] for champ in CHAMPS_UTILISATEUR_AUTH}


def convertir_profil_utilisateur(ligne, surveillances):
    """Transforme une ligne SQLite en profil complet serialisable."""
    profil = {champ: ligne[champ] for champ in CHAMPS_PROFIL_UTILISATEUR}
    profil["surveillances"] = surveillances
    return profil


def convertir_desabonnement(ligne):
    """Transforme une ligne SQLite en contexte de desabonnement."""
    if ligne is None:
        return None
    return {champ: ligne[champ] for champ in CHAMPS_DESABONNEMENT}


def inserer_demande_inspection(connexion, inspection):
    """Insere une demande d'inspection et retourne son identifiant."""
    parametres = tuple(inspection[champ] for champ in CHAMPS_INSPECTION[1:-1])
    try:
        curseur = connexion.execute(
            construire_requete_insertion_inspection(), parametres
        )
    except sqlite3.Error as exc:
        raise RuntimeError("L'enregistrement de la demande a echoue.") from exc
    return curseur.lastrowid


def charger_demande_inspection(connexion, inspection_id):
    """Charge une demande d'inspection a partir de son identifiant."""
    try:
        ligne = connexion.execute(
            construire_requete_inspection(), (inspection_id,)
        ).fetchone()
    except sqlite3.Error as exc:
        raise RuntimeError("La lecture de la demande a echoue.") from exc
    return convertir_inspection(ligne) if ligne else None


def creer_demande_inspection(chemin_db, inspection):
    """Insere une demande d'inspection et retourne la ressource creee."""
    connexion = ouvrir_connexion(chemin_db)
    try:
        inspection_id = inserer_demande_inspection(connexion, inspection)
        resultat = charger_demande_inspection(connexion, inspection_id)
        if resultat is None:
            raise RuntimeError("La creation de la demande a echoue.")
        connexion.commit()
        return resultat
    except RuntimeError as exc:
        connexion.rollback()
        raise RuntimeError("La creation de la demande a echoue.") from exc
    finally:
        connexion.close()


def executer_suppression_inspection(connexion, inspection_id):
    """Supprime une demande d'inspection et indique si elle existait."""
    try:
        curseur = connexion.execute(
            construire_requete_suppression_inspection(), (inspection_id,)
        )
    except sqlite3.Error as exc:
        raise RuntimeError("La suppression de la demande a echoue.") from exc
    return curseur.rowcount > 0


def supprimer_demande_inspection(chemin_db, inspection_id):
    """Supprime une demande d'inspection a partir de son identifiant."""
    connexion = ouvrir_connexion(chemin_db)
    try:
        supprimee = executer_suppression_inspection(connexion, inspection_id)
        if not supprimee:
            connexion.rollback()
            return False
        connexion.commit()
        return True
    except RuntimeError as exc:
        connexion.rollback()
        raise RuntimeError("La suppression de la demande a echoue.") from exc
    finally:
        connexion.close()


def inserer_utilisateur(connexion, utilisateur):
    """Insere un utilisateur et retourne son identifiant."""
    parametres = (
        utilisateur["nom_complet"],
        utilisateur["courriel"],
        utilisateur["mot_de_passe"],
    )
    try:
        curseur = connexion.execute(
            construire_requete_insertion_utilisateur(), parametres
        )
    except sqlite3.IntegrityError as exc:
        if "courriel" in str(exc).lower():
            raise CourrielUtilisateurExistantError(
                "Le courriel existe deja."
            ) from exc
        raise RuntimeError("La creation du profil a echoue.") from exc
    except sqlite3.Error as exc:
        raise RuntimeError("La creation du profil a echoue.") from exc
    return curseur.lastrowid


def inserer_surveillances(connexion, utilisateur_id, etablissements):
    """Insere la liste de surveillance d'un utilisateur."""
    requete = construire_requete_insertion_surveillance()
    for nom in etablissements:
        try:
            connexion.execute(requete, (utilisateur_id, nom))
        except sqlite3.Error as exc:
            raise RuntimeError("La creation du profil a echoue.") from exc


def charger_utilisateur(connexion, utilisateur_id):
    """Charge un profil utilisateur a partir de son identifiant."""
    try:
        return connexion.execute(
            construire_requete_utilisateur(), (utilisateur_id,)
        ).fetchone()
    except sqlite3.Error as exc:
        raise RuntimeError("La lecture du profil a echoue.") from exc


def charger_surveillances(connexion, utilisateur_id):
    """Charge les etablissements surveilles d'un utilisateur."""
    try:
        lignes = connexion.execute(
            construire_requete_surveillances(), (utilisateur_id,)
        ).fetchall()
    except sqlite3.Error as exc:
        raise RuntimeError("La lecture du profil a echoue.") from exc
    return [ligne["nom_etablissement"] for ligne in lignes]


def charger_utilisateur_authentification(chemin_db, courriel):
    """Charge un utilisateur pour verifier ses identifiants."""
    connexion = ouvrir_connexion(chemin_db)
    try:
        ligne = connexion.execute(
            construire_requete_utilisateur_auth(), (courriel,)
        ).fetchone()
        return convertir_utilisateur_auth(ligne) if ligne else None
    except sqlite3.Error as exc:
        raise RuntimeError("La lecture du profil a echoue.") from exc
    finally:
        connexion.close()


def charger_surveillances_detail(connexion, utilisateur_id):
    """Charge les surveillances detaillees d'un utilisateur."""
    try:
        lignes = connexion.execute(
            construire_requete_surveillances_detail(), (utilisateur_id,)
        ).fetchall()
    except sqlite3.Error as exc:
        raise RuntimeError("La lecture du profil a echoue.") from exc
    return convertir_surveillances(lignes)


def charger_profil_utilisateur(chemin_db, utilisateur_id):
    """Charge le profil complet d'un utilisateur."""
    connexion = ouvrir_connexion(chemin_db)
    try:
        ligne = connexion.execute(
            construire_requete_profil_utilisateur(), (utilisateur_id,)
        ).fetchone()
        if ligne is None:
            return None
        surveillances = charger_surveillances_detail(connexion, utilisateur_id)
        return convertir_profil_utilisateur(ligne, surveillances)
    except sqlite3.Error as exc:
        raise RuntimeError("La lecture du profil a echoue.") from exc
    finally:
        connexion.close()


def charger_nom_etablissement(connexion, nom_etablissement):
    """Charge le nom canonique d'un etablissement s'il existe."""
    try:
        ligne = connexion.execute(
            construire_requete_nom_etablissement(), (nom_etablissement,)
        ).fetchone()
    except sqlite3.Error as exc:
        raise RuntimeError("La lecture des donnees a echoue.") from exc
    return ligne["etablissement_nom"] if ligne else None


def supprimer_tokens_desabonnement_connexion(
    connexion, utilisateur_id, nom_etablissement
):
    """Supprime les tokens E4 d'un utilisateur pour un etablissement."""
    connexion.execute(
        construire_requete_suppression_tokens_desabonnement(),
        (utilisateur_id, nom_etablissement),
    )


def inserer_token_desabonnement_connexion(
    connexion, token, utilisateur_id, nom_etablissement
):
    """Insere un token E4 pour un utilisateur et un etablissement."""
    connexion.execute(
        construire_requete_insertion_token_desabonnement(),
        (token, utilisateur_id, nom_etablissement),
    )


def remplacer_token_desabonnement_connexion(
    connexion, token, utilisateur_id, nom_etablissement
):
    """Remplace le token E4 actif d'un utilisateur pour un etablissement."""
    try:
        supprimer_tokens_desabonnement_connexion(
            connexion, utilisateur_id, nom_etablissement
        )
        inserer_token_desabonnement_connexion(
            connexion, token, utilisateur_id, nom_etablissement
        )
    except sqlite3.Error as exc:
        raise RuntimeError("La creation du token a echoue.") from exc


def charger_desabonnement(chemin_db, token, nom_etablissement):
    """Charge le contexte d'un lien de desabonnement E4."""
    connexion = ouvrir_connexion(chemin_db)
    try:
        ligne = connexion.execute(
            construire_requete_desabonnement(), (token, nom_etablissement)
        ).fetchone()
        return convertir_desabonnement(ligne)
    except sqlite3.Error as exc:
        raise RuntimeError("La lecture du desabonnement a echoue.") from exc
    finally:
        connexion.close()


def inserer_surveillance(connexion, utilisateur_id, nom_etablissement):
    """Insere une surveillance et retourne son identifiant."""
    requete = construire_requete_insertion_surveillance()
    try:
        curseur = connexion.execute(
            requete, (utilisateur_id, nom_etablissement)
        )
    except sqlite3.IntegrityError as exc:
        raise SurveillanceExistanteError(
            "Etablissement deja surveille."
        ) from exc
    except sqlite3.Error as exc:
        raise RuntimeError("La creation de la surveillance a echoue.") from exc
    return curseur.lastrowid


def charger_surveillance(connexion, surveillance_id, utilisateur_id):
    """Charge une surveillance appartenant a un utilisateur."""
    requete = (
        f"SELECT {COLONNES_SURVEILLANCE_SQL} FROM surveillance "
        "WHERE id = ? AND utilisateur_id = ?"
    )
    try:
        ligne = connexion.execute(
            requete, (surveillance_id, utilisateur_id)
        ).fetchone()
    except sqlite3.Error as exc:
        raise RuntimeError("La lecture du profil a echoue.") from exc
    return convertir_surveillance(ligne) if ligne else None


def creer_surveillance(chemin_db, utilisateur_id, nom_etablissement):
    """Ajoute un etablissement a la surveillance d'un utilisateur."""
    connexion = ouvrir_connexion(chemin_db)
    try:
        nom = charger_nom_etablissement(connexion, nom_etablissement)
        if nom is None:
            return None
        surveillance_id = inserer_surveillance(connexion, utilisateur_id, nom)
        surveillance = charger_surveillance(connexion, surveillance_id,
                                            utilisateur_id)
        connexion.commit()
        return surveillance
    except SurveillanceExistanteError:
        connexion.rollback()
        raise
    except RuntimeError as exc:
        connexion.rollback()
        raise RuntimeError("La creation de la surveillance a echoue.") from exc
    finally:
        connexion.close()


def supprimer_surveillance(chemin_db, utilisateur_id, surveillance_id):
    """Supprime une surveillance appartenant a un utilisateur."""
    connexion = ouvrir_connexion(chemin_db)
    try:
        surveillance = charger_surveillance(connexion, surveillance_id,
                                            utilisateur_id)
        if surveillance is None:
            connexion.rollback()
            return False
        curseur = connexion.execute(
            construire_requete_suppression_surveillance(),
            (surveillance_id, utilisateur_id),
        )
        supprimer_tokens_desabonnement_connexion(
            connexion, utilisateur_id, surveillance["nom_etablissement"]
        )
        connexion.commit()
        return curseur.rowcount > 0
    except sqlite3.Error as exc:
        connexion.rollback()
        raise RuntimeError(
            "La suppression de la surveillance a echoue."
        ) from exc
    finally:
        connexion.close()


def mettre_a_jour_photo_profil(chemin_db, utilisateur_id, contenu, photo_type):
    """Met a jour la photo de profil d'un utilisateur."""
    connexion = ouvrir_connexion(chemin_db)
    try:
        curseur = connexion.execute(
            construire_requete_mise_a_jour_photo(),
            (contenu, photo_type, utilisateur_id),
        )
        connexion.commit()
        return curseur.rowcount > 0
    except sqlite3.Error as exc:
        connexion.rollback()
        raise RuntimeError("La mise a jour de la photo a echoue.") from exc
    finally:
        connexion.close()


def creer_utilisateur(chemin_db, utilisateur):
    """Insere un profil utilisateur et retourne la ressource creee."""
    connexion = ouvrir_connexion(chemin_db)
    try:
        utilisateur_id = inserer_utilisateur(connexion, utilisateur)
        inserer_surveillances(connexion, utilisateur_id,
                              utilisateur["etablissements_surveilles"])
        ligne = charger_utilisateur(connexion, utilisateur_id)
        etablissements = charger_surveillances(connexion, utilisateur_id)
        if ligne is None:
            raise RuntimeError("La creation du profil a echoue.")
        connexion.commit()
        return convertir_utilisateur(ligne, etablissements)
    except CourrielUtilisateurExistantError:
        connexion.rollback()
        raise
    except RuntimeError as exc:
        connexion.rollback()
        raise RuntimeError("La creation du profil a echoue.") from exc
    finally:
        connexion.close()


def charger_contrevenant(connexion, etablissement_id):
    """Charge un contrevenant actif par identifiant d'etablissement."""
    try:
        ligne = connexion.execute(
            construire_requete_contrevenant(), (etablissement_id,)
        ).fetchone()
    except sqlite3.Error as exc:
        raise RuntimeError("La lecture du contrevenant a echoue.") from exc
    return convertir_contrevenant(ligne) if ligne else None


def compter_contraventions_etablissement(connexion, etablissement_id):
    """Compte les contraventions liees a un etablissement."""
    try:
        ligne = connexion.execute(
            construire_requete_compter_contraventions(), (etablissement_id,)
        ).fetchone()
    except sqlite3.Error as exc:
        raise RuntimeError("Le comptage des contraventions a echoue.") from exc
    return ligne["total"] if ligne else 0


def modifier_nom_contrevenant(connexion, etablissement_id, nouveau_nom):
    """Met a jour le nom affiche du contrevenant."""
    try:
        connexion.execute(
            construire_requete_modifier_nom_contrevenant(),
            (nouveau_nom, etablissement_id),
        )
    except sqlite3.Error as exc:
        message = "La modification du contrevenant a echoue."
        raise RuntimeError(message) from exc


def modifier_nom_contraventions(connexion, etablissement_id, nouveau_nom):
    """Met a jour le nom affiche dans toutes les contraventions liees."""
    try:
        connexion.execute(
            construire_requete_modifier_nom_contraventions(),
            (nouveau_nom, etablissement_id),
        )
    except sqlite3.Error as exc:
        message = "La modification du contrevenant a echoue."
        raise RuntimeError(message) from exc


def supprimer_contraventions_etablissement(connexion, etablissement_id):
    """Supprime les contraventions liees et retourne le nombre efface."""
    try:
        curseur = connexion.execute(
            construire_requete_supprimer_contraventions(), (etablissement_id,)
        )
    except sqlite3.Error as exc:
        message = "La suppression du contrevenant a echoue."
        raise RuntimeError(message) from exc
    return curseur.rowcount


def marquer_contrevenant_supprime(connexion, etablissement_id):
    """Marque l'etablissement comme supprime pour les imports futurs."""
    try:
        connexion.execute(
            construire_requete_marquer_contrevenant_supprime(),
            (etablissement_id,),
        )
    except sqlite3.Error as exc:
        message = "La suppression du contrevenant a echoue."
        raise RuntimeError(message) from exc


def modifier_contrevenant(chemin_db, etablissement_id, nouveau_nom):
    """Renomme un contrevenant et toutes ses contraventions."""
    connexion = ouvrir_connexion(chemin_db)
    try:
        contrevenant = charger_contrevenant(connexion, etablissement_id)
        if contrevenant is None:
            return None
        total = compter_contraventions_etablissement(
            connexion, etablissement_id
        )
        modifier_nom_contrevenant(connexion, etablissement_id, nouveau_nom)
        modifier_nom_contraventions(connexion, etablissement_id, nouveau_nom)
        connexion.commit()
        return {
            "id": etablissement_id,
            "ancien_nom": contrevenant["nom"],
            "nouveau_nom": nouveau_nom,
            "contraventions_mises_a_jour": total,
        }
    except RuntimeError as exc:
        connexion.rollback()
        message = "La modification du contrevenant a echoue."
        raise RuntimeError(message) from exc
    finally:
        connexion.close()


def supprimer_contrevenant(chemin_db, etablissement_id):
    """Supprime toutes les contraventions d'un contrevenant actif."""
    connexion = ouvrir_connexion(chemin_db)
    try:
        contrevenant = charger_contrevenant(connexion, etablissement_id)
        if contrevenant is None:
            return None
        total = supprimer_contraventions_etablissement(
            connexion, etablissement_id
        )
        marquer_contrevenant_supprime(connexion, etablissement_id)
        connexion.commit()
        return {
            "id": etablissement_id,
            "nom": contrevenant["nom"],
            "contraventions_supprimees": total,
            "supprime": True,
        }
    except RuntimeError as exc:
        connexion.rollback()
        message = "La suppression du contrevenant a echoue."
        raise RuntimeError(message) from exc
    finally:
        connexion.close()


def rechercher_contraventions(chemin_db, type_recherche, texte):
    """Retourne les contraventions pour une recherche textuelle."""
    connexion = ouvrir_connexion(chemin_db)
    requete = construire_requete_recherche(type_recherche)
    try:
        lignes = executer_requete(connexion, requete, (f"%{texte}%",))
        return convertir_violations(lignes)
    finally:
        connexion.close()


def rechercher_contraventions_par_dates(chemin_db, date_debut, date_fin):
    """Retourne les contraventions dans un intervalle de dates ISO."""
    connexion = ouvrir_connexion(chemin_db)
    parametres = (compacter_date(date_debut), compacter_date(date_fin))
    try:
        lignes = executer_requete(connexion, construire_requete_intervalle(),
                                  parametres)
        return convertir_violations(lignes)
    finally:
        connexion.close()


def rechercher_contraventions_etablissement(chemin_db, nom):
    """Retourne les contraventions d'un etablissement exact."""
    connexion = ouvrir_connexion(chemin_db)
    requete = construire_requete_etablissement()
    try:
        lignes = executer_requete(connexion, requete, (nom,))
        return convertir_violations(lignes)
    finally:
        connexion.close()


def lister_noms_etablissements(chemin_db):
    """Retourne tous les noms distincts d'etablissements."""
    connexion = ouvrir_connexion(chemin_db)
    try:
        lignes = executer_requete(connexion, construire_requete_noms(), ())
        return convertir_noms(lignes)
    finally:
        connexion.close()


def lister_etablissements(chemin_db):
    """Retourne les etablissements avec leur nombre d'infractions."""
    connexion = ouvrir_connexion(chemin_db)
    try:
        lignes = executer_requete(
            connexion, construire_requete_etablissements(), ()
        )
        return convertir_etablissements(lignes)
    finally:
        connexion.close()
