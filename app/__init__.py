import os

from flask import Flask
from flask_wtf.csrf import CSRFProtect
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()
csrf = CSRFProtect()


def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=True)
    os.makedirs(app.instance_path, exist_ok=True)

    app.config.from_mapping(
        SECRET_KEY=os.environ.get("SECRET_KEY", "change-this-development-key"),
        SQLALCHEMY_DATABASE_URI=os.environ.get(
            "DATABASE_URL", "sqlite:///helpdesk.db"
        ),
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
    )
    if test_config:
        app.config.update(test_config)

    db.init_app(app)
    csrf.init_app(app)

    from app import models  # noqa: F401
    from app.routes import main

    app.register_blueprint(main)
    register_commands(app)
    return app


def register_commands(app):
    @app.cli.command("init-db")
    def init_db_command():
        """Create the database tables."""
        db.create_all()
        print("Database tables created.")

    @app.cli.command("seed-sample-data")
    def seed_sample_data_command():
        """Create a few example tickets for trying the application."""
        from app.models import Ticket

        db.create_all()
        if Ticket.query.first():
            print("Sample tickets already exist; no data was added.")
            return

        examples = [
            Ticket(
                title="Can't connect to campus Wi-Fi",
                description="My laptop sees the network but will not connect.",
                requester_name="Jamie Rivera",
                requester_email="jamie@example.edu",
                category="Network",
                priority="High",
                status="Open",
            ),
            Ticket(
                title="Request access to shared drive",
                description="Please grant access to the Biology department drive.",
                requester_name="Morgan Lee",
                requester_email="morgan@example.edu",
                category="Access",
                priority="Normal",
                status="In Progress",
                assigned_staff="Alex Chen",
            ),
            Ticket(
                title="Classroom projector help",
                description="The projector in room 204 is working again.",
                requester_name="Taylor Brown",
                requester_email="taylor@example.edu",
                category="Hardware",
                priority="Low",
                status="Resolved",
                assigned_staff="Sam Patel",
            ),
            Ticket(
                title="Install approved software",
                description="Need the approved statistics package for coursework.",
                requester_name="Casey Morgan",
                requester_email="casey@example.edu",
                category="Software",
                priority="Normal",
                status="Open",
            ),
        ]
        db.session.add_all(examples)
        db.session.commit()
        print("Added 4 sample tickets.")
