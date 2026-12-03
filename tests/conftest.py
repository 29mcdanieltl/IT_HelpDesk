import pytest

from app import create_app, db


@pytest.fixture
def app(tmp_path):
    application = create_app(
        {
            "TESTING": True,
            "SQLALCHEMY_DATABASE_URI": f"sqlite:///{tmp_path / 'test.db'}",
            "WTF_CSRF_ENABLED": False,
            "SECRET_KEY": "test-key",
        }
    )
    with application.app_context():
        db.create_all()
        yield application
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def ticket_data():
    return {
        "title": "Laptop will not start",
        "description": "The screen stays black when I press the power button.",
        "requester_name": "Jordan Smith",
        "requester_email": "jordan@example.edu",
        "category": "Hardware",
        "priority": "High",
        "status": "Open",
        "assigned_staff": "",
    }
