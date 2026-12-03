# Campus IT Help Desk

A beginner-friendly Flask application for submitting and tracking IT support tickets. Tickets and comments are stored in SQLite and remain available after restarting the app.

## Requirements

- Python 3.10 or later
- pip

## Install and run (Windows PowerShell)

From the project directory:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
$env:SECRET_KEY = "use-a-long-random-value-for-local-development"
flask --app run.py init-db
flask --app run.py run --debug
```

Open <http://127.0.0.1:5000> in your browser. Use `Ctrl+C` in PowerShell to stop the server. `SECRET_KEY` is used to sign form tokens; set a unique secret via an environment variable before deployment. The local development fallback should not be used in production.

## Load sample tickets

With the virtual environment activated and `SECRET_KEY` set, run:

```powershell
flask --app run.py seed-sample-data
```

Four example tickets will be added to the database. The command does not add duplicates when tickets already exist. To start over, stop the app and remove `app\instance\helpdesk.db` (this permanently deletes local ticket data).

## Run the tests

```powershell
python -m pytest
```

The tests use a temporary SQLite database and do not change your local tickets.

## Configuration and layout

- `DATABASE_URL` optionally selects another SQLAlchemy-supported database URL. By default SQLite stores data in `app\instance\helpdesk.db`.
- `SECRET_KEY` configures signed forms and CSRF protection.
- `app\models.py` defines tickets and comments; `app\routes.py` contains page handlers.
- `app\templates\` and `app\static\style.css` provide the plain HTML and responsive CSS interface.
- `tests\` covers ticket creation, listing/search/filtering, updates, validation, and comments.

No login or external service is required. Assignment is entered as an IT staff member's name.
# IT_HelpDesk
