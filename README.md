# Vanshavali — Family Tree (Paternal) - First Version

This is a minimal Flask-based prototype to upload a family Excel/CSV file, store individuals in SQLite, and visualize paternal (Y-line) ancestors.

Technologies used:
- Backend: `Flask` (Python)
- Data import: `pandas` (reads .xlsx or .csv)
- Database: `SQLite` (file `data.db`)
- Frontend: simple HTML + `vis-network` for tree visualization

Why this stack:
- Simple to run locally, minimal dependencies, and inexpensive to host on small cloud instances.
- Works well for <50 users and multiple families.

Run locally
```
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
export FLASK_APP=app.py
flask run --host=0.0.0.0
```

Open http://localhost:5000. Use `templates/template.csv` as a starting template (open in Excel and save as .xlsx if desired).

Deployment notes (low-cost options):
- Render (https://render.com) — deploy the Flask app and use the persistent disk for `data.db`.
- Railway / Fly / DigitalOcean App Platform — small plans can host this app cheaply.

For a production-ready system I recommend migrating to Postgres (Supabase or managed Postgres) and adding authentication.
