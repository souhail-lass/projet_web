# INF5190 – Projet de session Hiver 2026
# Inspections alimentaires – Ville de Montréal

## ⚠️ READ THIS ENTIRE FILE BEFORE WRITING ANY CODE ⚠️

---

## Your Role

You are a senior Python/Flask engineer building a graded university project.
Quality is non-negotiable. You will build features one at a time and
SELF-VERIFY each one using automated checks before declaring it done.
You do not ask the user to test things manually — YOU test them yourself.

---

## Self-Verification Protocol (MANDATORY after every feature)

After completing any feature, you MUST run ALL of the following checks
in order. Do not stop until every check passes.

### Step 1 — Pycodestyle
```bash
pycodestyle $(find . -name "*.py" -not -path "./.venv/*")
```
Expected: zero output. If any output → fix and re-run until clean.

### Step 2 — Flask starts cleanly
```bash
pkill -f "flask run" 2>/dev/null; sleep 1
FLASK_APP=app.py flask run --port 5000 &
FLASK_PID=$!
sleep 3
curl -s -o /dev/null -w "%{http_code}" http://localhost:5000/ \
  | grep -q "200" && echo "PASS Flask" || echo "FAIL Flask"
```

### Step 3 — Feature-specific automated tests
Each feature section in CODEX_PLAYBOOK.md defines EXACT curl commands.
Run them, capture output, verify expected results.

### Step 4 — Cleanup
```bash
kill $FLASK_PID 2>/dev/null
```

### Step 5 — Report
Print a verification report before moving on:
```
=== VERIFICATION REPORT: [FEATURE NAME] ===
PASS pycodestyle
PASS Flask startup
PASS [test name]: [actual result]
PASS [test name]: [actual result]
===========================================
```
If ANY item is FAIL → fix and re-run ALL steps from Step 1.
Never move to the next feature until all items show PASS.

---

## Project Overview

Build a Flask web application using open data from the City of Montreal
about food inspection violations.

Data source CSV:
https://data.montreal.ca/dataset/05a9e718-6810-4e73-8bb9-5955efeb91a0/resource/7f939a08-be8a-45e1-b208-d8744dca8fc6/download/violations.csv

---

## Stack — NON-NEGOTIABLE

- Python 3.11+, Flask 3.x, SQLite 3 (built-in sqlite3 — NO ORM)
- APScheduler, jsonschema, PyYAML, requests, werkzeug

---

## Project Structure (maintain exactly)

```
/
├── .codex/AGENTS.md
├── db/db.sql               ← CREATE TABLE only
├── db/app.db               ← always empty (for grading)
├── static/css/style.css
├── static/js/main.js
├── templates/base.html     ← and one per page
├── raml/api.raml
├── import_data.py          ← A1 standalone script
├── app.py                  ← Flask entry point
├── db.py                   ← ALL SQL queries
├── scheduler.py            ← APScheduler
├── config.yaml             ← ALL config values
├── config_schema.md
├── correction.md
└── requirements.txt
```

---

## Code Quality Rules (40% of grade — qualite.pdf)

- Max 25 lines per function — count them
- One function = one operation
- Function names start with a verb (get_, create_, send_, fetch_, parse_)
- Every function has a docstring
- Every class has a docstring and one responsibility
- Python: snake_case, 4-space indent, PEP8, max 79 chars/line
- JS/HTML/CSS: camelCase vars, 2-space indent
- NO TABS anywhere
- No SQL outside db.py
- No inline JS or CSS in HTML templates
- No hardcoded config values in .py files
- All exceptions caught — users never see stack traces
- @app.errorhandler for 404 and 500

---

## Web Standards (qualite.pdf)

- HTML: W3C valid, `<html lang="fr">`, lowercase tags/attrs/classes, semantic elements
- CSS: W3C valid, responsive (Bootstrap 5 CDN is fine)
- REST URLs: /api/resource (plural nouns, no verbs)
- HTTP status codes: 200, 201, 204, 400, 401, 404, 409
- All REST endpoints return JSON, documented in RAML at /doc
- POST/PUT/PATCH returns the created/updated resource as JSON
- POST-REDIRECT-GET for all HTML forms
- Frontend AND backend validation on every form

---

## Database Rules

- db/db.sql: CREATE TABLE + CREATE INDEX only
- db/app.db: always empty
- import_data.py: never creates or drops tables
- PRAGMA foreign_keys = ON in every connection
- All DB code in db.py

---

## Feature Build Order

A1 → A2 → A3 → A4 → A5 → A6 → B1 → C1 → C2 → C3 → D1 → D2 → D3 → D4 → E1 → E2 → E3 → E4 → F1

Never start a feature until the previous one passes full verification.

---

## D4 Test Credentials

For D4 Basic Auth verification, use the credentials from `config.yaml`:

- Utilisateur: `admin`
- Mot de passe: `admin123`
