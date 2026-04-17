"""Acces aux donnees SQLite pour les contraventions alimentaires."""

import sqlite3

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
COLONNES_SQL = ", ".join(CHAMPS_VIOLATION)
COLONNES_INSPECTION_SQL = ", ".join(CHAMPS_INSPECTION)
COLONNES_CONTREVENANT_SQL = ", ".join(CHAMPS_CONTREVENANT)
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


def assurer_schema_contrevenants(chemin_db):
    """Applique la migration D3 sur la base existante si necessaire."""
    connexion = ouvrir_connexion(chemin_db)
    try:
        assurer_colonnes_contrevenants(connexion)
        initialiser_nom_source(connexion)
        initialiser_business_id_reference(connexion)
        creer_indexs_contrevenants(connexion)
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
