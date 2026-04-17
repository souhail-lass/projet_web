# Correction – INF5190 Projet de session Hiver 2026

## Auteurs
- [Votre nom] — [code permanent]
- [Coéquipier nom] — [code permanent] (si applicable)

## Technologies
- Python 3.11, Flask 3.x, SQLite 3
- APScheduler, jsonschema, PyYAML, requests

## Configuration
Voir `config_schema.md` pour la documentation complète du fichier `config.yaml`.

Identifiants pour les tests D4 Basic Auth:
- Utilisateur: `admin`
- Mot de passe: `admin123`

---

## Fonctionnalités développées

### A1 – Import CSV (10 XP)
**Comment tester:**
1. S'assurer que la base de données existe: `python3 -c "import sqlite3; sqlite3.connect('db/app.db')"`
2. Exécuter le script: `python3 import_data.py`
3. Vérifier que les données ont été insérées: `python3 -c "import sqlite3; c=sqlite3.connect('db/app.db'); print(c.execute('SELECT COUNT(*) FROM contravention').fetchone())"`

---

### A2 – Application Flask + Recherche (10 XP)
**Comment tester:**
1. Démarrer l'application: `flask run`
2. Ouvrir http://localhost:5000
3. Rechercher par nom d'établissement, propriétaire, ou rue
4. Vérifier que les résultats s'affichent sur une nouvelle page

---

### A3 – BackgroundScheduler (5 XP)
**Comment tester:**
1. Démarrer l'application: `flask run`
2. Le scheduler s'exécute à minuit automatiquement
3. Pour tester manuellement, appeler: `GET /admin/sync` (route de test uniquement)

---

### A4 – REST API par dates (10 XP)
**Comment tester:**
```
GET http://localhost:5000/contrevenants?du=2022-01-01&au=2024-12-31
```
Retourne une liste JSON de contraventions entre ces dates.
Documentation RAML: http://localhost:5000/doc

---

### A5 – Recherche Ajax par dates (10 XP)
**Comment tester:**
1. Ouvrir http://localhost:5000
2. Remplir le formulaire de recherche rapide avec deux dates
3. Cliquer Rechercher — le tableau s'affiche sans rechargement de page

---

### A6 – Recherche Ajax par restaurant (10 XP)
**Comment tester:**
1. Ouvrir http://localhost:5000
2. Utiliser la liste déroulante des restaurants
3. Sélectionner un restaurant — les infractions s'affichent sans rechargement

---

### B1 – Courriel des nouvelles contraventions (5 XP)
**Comment tester:**
1. Configurer l'adresse courriel dans `config.yaml`
2. Exécuter l'import: `python3 import_data.py`
3. Si de nouvelles contraventions sont détectées, un courriel est envoyé

---

### C1 – REST: liste établissements JSON (10 XP)
**Comment tester:**
```
GET http://localhost:5000/api/etablissements
```
Retourne la liste triée par nombre d'infractions décroissant.

---

### C2 – REST: liste établissements XML (5 XP)
**Comment tester:**
```
GET http://localhost:5000/api/etablissements.xml
```
Retourne le même contenu en XML UTF-8.

---

### C3 – REST: liste établissements CSV (5 XP)
**Comment tester:**
```
GET http://localhost:5000/api/etablissements.csv
```
Retourne le même contenu en CSV UTF-8.

---

### D1 – REST: créer demande d'inspection (15 XP)
**Comment tester:**
```
POST http://localhost:5000/api/inspections
Content-Type: application/json

{
  "nom_etablissement": "Restaurant Test",
  "adresse": "123 rue Test",
  "ville": "Montréal",
  "date_visite": "2026-05-01",
  "nom_client": "Tremblay",
  "prenom_client": "Jean",
  "description": "Problème de propreté observé"
}
```
Page de plainte: http://localhost:5000/plainte

---

### D2 – REST: supprimer demande d'inspection (5 XP)
**Comment tester:**
```
DELETE http://localhost:5000/api/inspections/1
```
Retourne HTTP 204 si supprimé, 404 si inexistant.

---

### D3 – Modifier/supprimer contrevenants (15 XP)
**Comment tester:**
1. Ouvrir http://localhost:5000 et faire une recherche
2. Dans les résultats, cliquer Modifier ou Supprimer sur un contrevenant
3. Les changements persistent après synchronisation quotidienne

---

### D4 – Basic Auth pour D3 (15 XP)
**Comment tester:**
Les routes de modification/suppression requièrent Basic Auth.
- Les identifiants proviennent de `config.yaml` (`auth.utilisateur`,
  `auth.mot_de_passe`).
- Utilisateur: `admin`
- Mot de passe: `admin123`

---

### E1 – REST: créer profil utilisateur (15 XP)
**Comment tester:**
```
POST http://localhost:5000/api/utilisateurs
Content-Type: application/json

{
  "nom_complet": "Marie Dupont",
  "courriel": "marie@example.com",
  "mot_de_passe": "motdepasse123",
  "etablissements_surveilles": ["Restaurant A", "Café B"]
}
```

---

### E2 – Page profil + auth + photo (15 XP)
**Comment tester:**
1. Créer un compte: http://localhost:5000/inscription
2. Se connecter: http://localhost:5000/connexion
3. Modifier la liste de surveillance et téléverser une photo (jpg/png)

---

### E3 – Courriel surveillance (5 XP)
**Comment tester:**
1. Créer un profil avec un établissement surveillé
2. Lors du prochain import avec de nouvelles contraventions, un courriel est envoyé

---

### E4 – Lien désabonnement (10 XP)
**Comment tester:**
1. Recevoir le courriel E3
2. Cliquer le lien de désabonnement
3. Confirmer sur la page HTML — le restaurant est retiré du profil

---

## Notes de déploiement (F1)
URL de l'application déployée: https://VOTRE-URL-ICI
