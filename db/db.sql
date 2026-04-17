-- INF5190 – Projet de session Hiver 2026
-- Database schema for food inspection violations app
-- Run this file once to initialize the database structure.
-- To create: sqlite3 db/app.db < db/db.sql

PRAGMA foreign_keys = ON;

-- Establishments that received violations
CREATE TABLE IF NOT EXISTS etablissement (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    nom         TEXT    NOT NULL,
    nom_source  TEXT,
    business_id_reference TEXT,
    proprietaire TEXT,
    adresse     TEXT,
    ville       TEXT,
    statut      TEXT,
    date_statut TEXT,
    categorie   TEXT,
    nom_modifie INTEGER NOT NULL DEFAULT 0,
    supprime    INTEGER NOT NULL DEFAULT 0
);

-- Individual violations linked to an establishment
CREATE TABLE IF NOT EXISTS contravention (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    etablissement_id    INTEGER NOT NULL,
    id_poursuite        TEXT,
    business_id         TEXT,
    date                TEXT,
    description         TEXT,
    adresse             TEXT,
    date_jugement       TEXT,
    etablissement_nom   TEXT,
    montant             REAL,
    proprietaire        TEXT,
    ville               TEXT,
    statut              TEXT,
    date_statut         TEXT,
    categorie           TEXT,
    FOREIGN KEY (etablissement_id) REFERENCES etablissement(id)
        ON DELETE CASCADE
);

-- Index for common search patterns
CREATE INDEX IF NOT EXISTS idx_contravention_etablissement
    ON contravention(etablissement_id);

CREATE INDEX IF NOT EXISTS idx_contravention_date
    ON contravention(date);

CREATE INDEX IF NOT EXISTS idx_etablissement_nom
    ON etablissement(nom);

CREATE INDEX IF NOT EXISTS idx_etablissement_proprietaire
    ON etablissement(proprietaire);

CREATE INDEX IF NOT EXISTS idx_etablissement_business_ref
    ON etablissement(business_id_reference);

CREATE INDEX IF NOT EXISTS idx_etablissement_supprime
    ON etablissement(supprime);

-- Inspection requests (D1/D2)
CREATE TABLE IF NOT EXISTS demande_inspection (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    nom_etablissement TEXT  NOT NULL,
    adresse         TEXT    NOT NULL,
    ville           TEXT    NOT NULL,
    date_visite     TEXT    NOT NULL,
    nom_client      TEXT    NOT NULL,
    prenom_client   TEXT    NOT NULL,
    description     TEXT    NOT NULL,
    date_creation   TEXT    NOT NULL DEFAULT (datetime('now'))
);

-- User profiles (E1/E2)
CREATE TABLE IF NOT EXISTS utilisateur (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    nom_complet     TEXT    NOT NULL,
    courriel        TEXT    NOT NULL UNIQUE,
    mot_de_passe    TEXT    NOT NULL,
    photo_profil    BLOB,
    photo_type      TEXT,
    date_creation   TEXT    NOT NULL DEFAULT (datetime('now'))
);

-- Establishments watched by users (E1/E2/E3/E4)
CREATE TABLE IF NOT EXISTS surveillance (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    utilisateur_id  INTEGER NOT NULL,
    nom_etablissement TEXT  NOT NULL,
    FOREIGN KEY (utilisateur_id) REFERENCES utilisateur(id)
        ON DELETE CASCADE,
    UNIQUE(utilisateur_id, nom_etablissement)
);

-- Unsubscribe tokens for surveillance emails (E4)
CREATE TABLE IF NOT EXISTS token_desabonnement (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    token           TEXT    NOT NULL UNIQUE,
    utilisateur_id  INTEGER NOT NULL,
    nom_etablissement TEXT  NOT NULL,
    date_creation   TEXT    NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (utilisateur_id) REFERENCES utilisateur(id)
        ON DELETE CASCADE,
    UNIQUE(utilisateur_id, nom_etablissement)
);

CREATE INDEX IF NOT EXISTS idx_token_desabonnement_token
    ON token_desabonnement(token);

-- Track last import timestamp for detecting new violations (B1/E3)
CREATE TABLE IF NOT EXISTS importation (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    date_importation TEXT   NOT NULL DEFAULT (datetime('now')),
    nb_nouvelles    INTEGER NOT NULL DEFAULT 0
);
