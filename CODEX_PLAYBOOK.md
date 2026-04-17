# 🎯 Codex CLI Playbook – INF5190 Hiver 2026
# Use these prompts IN ORDER. Do not skip ahead.

---

## ⚡ SETUP PROMPT (Run this FIRST, before anything else)

Paste this as your very first message in Codex:

---

```
Read .codex/AGENTS.md completely before doing anything else.

This is a graded university project (INF5190 – Programmation web avancée).
The quality criteria in AGENTS.md are MANDATORY — they account for 40% of my grade.

After reading AGENTS.md, confirm:
1. The tech stack (Python 3, Flask 3, SQLite 3 — no ORM)
2. That pycodestyle must pass with ZERO errors on every Python file
3. The maximum 25 lines per function rule
4. The REST URL naming conventions
5. That all config values go in config.yaml

Do NOT write any code yet. Just confirm your understanding.
```

---

## 📦 FEATURE A1 — CSV Import Script (10 XP)

```
Build feature A1: a standalone Python script called import_data.py.

Requirements:
- Downloads the CSV from the URL in config.yaml (donnees.url)
- Reads config.yaml with PyYAML to get the DB path and CSV URL
- Parses the CSV with Python's csv module (not pandas)
- Inserts data into the `etablissement` and `contravention` tables
- Script assumes the DB already exists (do NOT create tables or drop data)
- Handle duplicates gracefully (use INSERT OR IGNORE or check before insert)
- Every function has a docstring and does ONE thing
- Every function is max 25 lines
- Functions named with verbs: telecharger_csv(), inserer_contraventions(), etc.
- ALL exceptions caught and printed clearly (no stack traces to user)

After writing the script, run:
  pycodestyle import_data.py
Fix ALL errors before finishing.

Acceptance criteria:
- pycodestyle import_data.py → zero output
- python3 import_data.py → runs without errors
- SELECT COUNT(*) FROM contravention → returns > 0 rows
```

---

## 🌐 FEATURE A2 — Flask App + Search (10 XP)

```
Build feature A2: the core Flask application.

Files to create:
- app.py (Flask entry point, max 25 lines per function)
- db.py (ALL database queries, no SQL anywhere else)
- templates/base.html (responsive base template, Bootstrap 5 CDN)
- templates/index.html (homepage with search form)
- templates/resultats.html (search results page)
- static/css/style.css (custom styles)

Requirements:
- app.py reads config from config.yaml at startup
- Homepage (GET /) has a search form with 3 fields:
    * Nom d'établissement
    * Propriétaire
    * Rue
- Form uses POST-REDIRECT-GET pattern
- Results page (GET /resultats?q=...&type=...) shows all matching violations
- Each result shows ALL available violation data
- Restaurants can appear multiple times (one row per violation)
- HTML must be semantically correct (nav, main, section, etc.)
- HTML lang="fr" on <html> tag
- Responsive on mobile/tablet/desktop
- ALL HTML must pass W3C validator
- Error handler for 404 and 500 (friendly pages, no stack traces)

After writing, run:
  pycodestyle app.py db.py
Fix ALL errors. Then:
  flask run
Verify the search works for each of the 3 search types.
```

---

## ⏰ FEATURE A3 — Background Scheduler (5 XP)

```
Build feature A3: add APScheduler to the Flask app.

File to create: scheduler.py

Requirements:
- Create a BackgroundScheduler that runs daily at midnight
- The job calls the same import logic from import_data.py (refactor into shared module if needed)
- Scheduler is started in app.py when Flask starts (not in debug reloader child process)
- Use: if not app.debug or os.environ.get('WERKZEUG_RUN_MAIN') == 'true':
- Scheduler shuts down cleanly on app exit (atexit)
- Every function has docstring, max 25 lines

Run pycodestyle on all .py files after. Zero errors required.

Acceptance: flask run starts without errors, scheduler is initialized (log message).
```

---

## 📡 FEATURE A4 — REST API by Date Range (10 XP)

```
Build feature A4: a REST endpoint for violations by date range.

Requirements:
- Route: GET /contrevenants?du=YYYY-MM-DD&au=YYYY-MM-DD
- Dates are in ISO 8601 format
- Returns JSON array of violations in that date range
- Each violation includes all available fields
- HTTP 400 with JSON error if dates are missing or invalid format
- HTTP 200 with JSON array on success
- Add route GET /doc that renders the RAML documentation as HTML
- Create raml/api.raml documenting this endpoint (URL, params, response codes, example)

Install raml2html if needed: npm install -g raml2html
Or use a Python RAML renderer.

Run pycodestyle on modified .py files. Zero errors.

Acceptance:
- GET /contrevenants?du=2022-01-01&au=2024-12-31 → JSON array
- GET /contrevenants → HTTP 400 with JSON error message
- GET /doc → HTML page with API documentation
```

---

## 🔍 FEATURE A5 — Ajax Date Search on Homepage (10 XP)

```
Build feature A5: Ajax date search on the homepage.

Requirements:
- Add a second search form on index.html with two date inputs (du, au)
- When user submits, JavaScript sends GET /contrevenants?du=...&au=... via fetch()
- No page reload
- On success: display a table below the form with 2 columns:
    * Nom de l'établissement
    * Nombre de contraventions durant cette période
- On error: display a friendly error message
- Frontend validation: both dates required, du <= au
- JavaScript goes in static/js/main.js (NOT inline in HTML)
- No framework required — vanilla fetch() is fine

Acceptance:
- Search with valid dates → table appears without page reload
- Search with missing date → frontend validation message appears
- Search with du > au → frontend validation message appears
```

---

## 🏪 FEATURE A6 — Ajax Search by Restaurant (10 XP)

```
Build feature A6: Ajax search by restaurant name.

Requirements:
- Add a dropdown (<select>) on the homepage populated with ALL distinct establishment names
- Create a REST endpoint: GET /api/etablissement/<nom> that returns all violations for that establishment
- When user selects a restaurant and clicks search, fetch() calls this endpoint
- Display all infraction details in a table without page reload
- The dropdown is populated on page load via: GET /api/etablissements/noms → returns JSON array of names
- Both new REST endpoints documented in raml/api.raml and visible at /doc
- HTTP 404 if establishment not found

Run pycodestyle. Zero errors.

Acceptance:
- Dropdown populated with real restaurant names on page load
- Selecting a restaurant and searching → infraction details appear below
```

---

## 📧 FEATURE B1 — Email New Violations (5 XP)

```
Build feature B1: email notification for new violations.

Requirements:
- After each data import, detect violations that are NEW since the last import
- Build a deduplicated list of new violating establishment names
- Send an email to the address in config.yaml (email.destinataire)
- Use Python's smtplib with STARTTLS
- Email credentials come from config.yaml ONLY
- Store import timestamps in the `importation` table to detect new violations
- Only send email if there are new violations
- Function names: detecter_nouvelles_contraventions(), envoyer_courriel_violations(), etc.
- ALL email config from config.yaml

Run pycodestyle. Zero errors.

Acceptance:
- Run import_data.py twice — second run detects 0 new violations, no email
- Manually add a fake violation to DB, run import → email sent (check inbox)
```

---

## 📋 FEATURE C1 — REST Establishments JSON (10 XP)

```
Build feature C1: REST endpoint listing all establishments with infraction counts.

Requirements:
- Route: GET /api/etablissements
- Returns JSON array, each item has:
    * nom (string)
    * nb_infractions (integer)
- Sorted by nb_infractions descending
- Documented in RAML at /doc
- Content-Type: application/json
- HTTP 200 on success

Acceptance:
- GET /api/etablissements → sorted JSON array
- First item has highest infraction count
- /doc shows this endpoint documented
```

---

## 🗂️ FEATURE C2 — REST Establishments XML (5 XP)

```
Build feature C2: same data as C1 but in XML.

Requirements:
- Route: GET /api/etablissements.xml
- Returns same data as C1 but as valid XML
- Encoding: UTF-8
- Content-Type: application/xml; charset=utf-8
- Documented in RAML at /doc

Example output:
<?xml version="1.0" encoding="UTF-8"?>
<etablissements>
  <etablissement>
    <nom>Restaurant ABC</nom>
    <nb_infractions>12</nb_infractions>
  </etablissement>
</etablissements>

Acceptance:
- GET /api/etablissements.xml → valid XML, UTF-8 encoded
```

---

## 📄 FEATURE C3 — REST Establishments CSV (5 XP)

```
Build feature C3: same data as C1 but in CSV.

Requirements:
- Route: GET /api/etablissements.csv
- Returns same data as C1 as CSV
- Encoding: UTF-8
- Content-Type: text/csv; charset=utf-8
- First row is header: nom,nb_infractions
- Documented in RAML at /doc

Acceptance:
- GET /api/etablissements.csv → downloadable CSV file
```

---

## 🔧 FEATURE D1 — Create Inspection Request (15 XP)

```
Build feature D1: REST endpoint to create an inspection request + complaint page.

REST endpoint:
- Route: POST /api/inspections
- Accepts JSON with these fields (ALL required):
    * nom_etablissement (string)
    * adresse (string)
    * ville (string)
    * date_visite (string, ISO 8601 date)
    * nom_client (string)
    * prenom_client (string)
    * description (string)
- Validate with jsonschema (define the schema in a separate dict/file)
- HTTP 400 with JSON error details if validation fails
- HTTP 201 with the created inspection object if success
- Store in demande_inspection table
- Documented in RAML at /doc

Complaint page:
- Route: GET /plainte → renders a form
- The form has all 7 fields with frontend validation (JS)
- On submit, JS sends POST /api/inspections via fetch() (NOT a regular form submit)
- On success: display confirmation message
- On error: display error message

Run pycodestyle. Zero errors.

Acceptance:
- Valid POST → HTTP 201 + JSON with created object
- Missing field POST → HTTP 400 + JSON error
- GET /plainte → form renders
- Fill form and submit → inspection created, confirmation shown
```

---

## 🗑️ FEATURE D2 — Delete Inspection Request (5 XP)

```
Build feature D2: REST endpoint to delete an inspection request.

Requirements:
- Route: DELETE /api/inspections/<id>
- HTTP 204 No Content on success
- HTTP 404 with JSON error if ID not found
- Documented in RAML at /doc

Acceptance:
- DELETE /api/inspections/1 → 204 (if exists)
- DELETE /api/inspections/9999 → 404 JSON error
```

---

## ✏️ FEATURE D3 — Modify/Delete Contrevenants in UI (15 XP)

```
Build feature D3: add modify/delete to the A5 search results.

Requirements:
- In the A5 results table, add action buttons per row: [Modifier] [Supprimer]
- Modifier: opens an inline form (or modal) to edit the establishment name
- Supprimer: shows confirmation then sends DELETE request via Ajax
- When a contrevenant is modified → ALL its contraventions are updated
- When a contrevenant is deleted → ALL its contraventions are deleted
- Changes PERSIST through daily synchronization (add a "modified" or "deleted" flag to DB)
- New REST endpoints:
    * PUT /api/contrevenants/<id> → modify
    * DELETE /api/contrevenants/<id> → delete
- Both return useful JSON responses
- Both documented in RAML at /doc
- Success → display confirmation message in UI
- Error → display error message in UI

Run pycodestyle. Zero errors.
```

---

## 🔐 FEATURE D4 — Basic Auth for D3 (15 XP)

```
Build feature D4: protect D3 modification/deletion routes with HTTP Basic Auth.

Requirements:
- The PUT /api/contrevenants/<id> and DELETE /api/contrevenants/<id> routes require Basic Auth
- Credentials are in config.yaml (auth.utilisateur, auth.mot_de_passe)
- Return HTTP 401 with WWW-Authenticate header if credentials are missing/wrong
- The UI (D3) should prompt for credentials before sending modify/delete requests
  (use browser's built-in Basic Auth dialog, or add username/password fields in the UI)
- Document in AGENTS.md and correction.md the test credentials

Test credentials:
  utilisateur: admin
  mot_de_passe: admin123

Acceptance:
- PUT /api/contrevenants/1 without auth → 401
- PUT /api/contrevenants/1 with correct auth + valid body → 200
- DELETE /api/contrevenants/1 without auth → 401
```

---

## 👤 FEATURE E1 — Create User Profile REST (15 XP)

```
Build feature E1: REST endpoint to create a user profile.

Requirements:
- Route: POST /api/utilisateurs
- Accepts JSON:
    * nom_complet (string, required)
    * courriel (string, required, valid email format)
    * mot_de_passe (string, required, min 8 chars)
    * etablissements_surveilles (array of strings, required, can be empty)
- Validate with jsonschema
- Hash the password before storing (use werkzeug.security.generate_password_hash)
- HTTP 201 with created user (WITHOUT password) on success
- HTTP 400 if validation fails
- HTTP 409 if email already exists
- Documented in RAML at /doc

Acceptance:
- Valid POST → 201 + user JSON (no password field)
- Duplicate email → 409
- Invalid email format → 400
```

---

## 🖼️ FEATURE E2 — User Profile Page + Auth + Photo (15 XP)

```
Build feature E2: user profile web page with authentication.

Pages to create:
- GET /inscription → registration form (calls POST /api/utilisateurs via fetch)
- GET /connexion → login form
- POST /connexion → authenticates user, stores session
- GET /profil → profile page (requires login, redirect to /connexion if not)
- POST /profil/photo → upload profile photo (jpg or png only, stored as BLOB in DB)
- GET /deconnexion → logs out, clears session

Profile page features:
- Shows current list of watched establishments
- Add/remove establishments from the watch list (Ajax calls)
- Upload a profile photo (jpg/png accepted only)
- Show the profile photo if one exists

Security:
- Use Flask sessions for authentication state
- Use werkzeug.security.check_password_hash for login verification
- Never store plaintext passwords

Run pycodestyle on all modified .py files. Zero errors.
```

---

## 📬 FEATURE E3 — Email Surveillance (5 XP)

```
Build feature E3: email users when a watched establishment gets a new violation.

Requirements:
- After each import, for each new violation detected:
    * Find all users who watch that establishment (check surveillance table)
    * Send each user an email with the establishment name and violation details
- Reuse the email sending logic from B1
- Only send to users who actually watch THAT specific establishment
- Handle email sending errors gracefully (log, don't crash the import)

Acceptance:
- Create a user profile watching "Restaurant XYZ"
- Add a new violation for "Restaurant XYZ" to the DB manually
- Run import → email sent to that user
```

---

## 🔕 FEATURE E4 — Unsubscribe Link (10 XP)

```
Build feature E4: unsubscribe link in surveillance emails.

Requirements:
- The E3 email contains a unique unsubscribe link per restaurant per user
  Format: GET /desabonnement?token=<TOKEN>&etablissement=<NOM>
- Generate a secure token (use secrets.token_urlsafe()) 
- Store token → user mapping (can be in-memory dict or a new DB table)
- The unsubscribe page shows a confirmation UI
- When confirmed, JS sends DELETE /api/surveillance/<id> via fetch()
- Create: DELETE /api/surveillance/<id> REST endpoint
  * Removes the establishment from user's watch list
  * Returns 204 on success
- Documented in RAML at /doc

Acceptance:
- Click unsubscribe link in email → confirmation page loads
- Confirm → establishment removed from user's watch list
```

---

## ☁️ FEATURE F1 — Cloud Deployment (15 XP)

```
Deploy the application to a cloud platform.

Recommended platforms (free tiers available):
- Render.com (easiest for Flask + SQLite)
- Railway.app
- Fly.io

Steps:
1. Create a Procfile: web: gunicorn app:app
2. Add gunicorn to requirements.txt
3. Handle environment variables for production (read config from env vars if set)
4. Deploy to chosen platform
5. Update correction.md with the live URL

The DB note: SQLite may need to be replaced with PostgreSQL for persistent storage
on some platforms. If so, use psycopg2 and adapt db.py queries.

Acceptance:
- Application accessible at a public URL
- All features work on the deployed version
- URL documented in correction.md
```

---

## 🏁 FINAL VERIFICATION PROMPT

Run this as your LAST Codex session:

```
Do a full quality audit of the entire project:

1. Run pycodestyle on every .py file and list any errors found
2. Check that every function has a docstring
3. Check that no function exceeds 25 lines
4. Verify correction.md lists every feature with test instructions
5. Verify config.yaml contains all config values (no hardcoded credentials in .py files)
6. Check that db/db.sql creates all tables correctly
7. Verify db/app.db exists and is empty
8. Verify all REST endpoints return proper HTTP status codes
9. Check that 404 and 500 error pages exist and don't show stack traces
10. Verify HTML templates have lang="fr" and proper semantic structure

Fix any issues found. Report what was fixed.
```
