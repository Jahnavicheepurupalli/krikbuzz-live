import pytest
from app import create_app
from app.config import TestingConfig
from app.extensions import db
from app.routes.chat import reset_rate_limits
from app.services.auth_service import bootstrap_admin


@pytest.fixture()
def app():
    app = create_app(TestingConfig)
    with app.app_context():
        db.create_all()
        bootstrap_admin("Admin", "admin@krikbuzz.live", "admin123")
        reset_rate_limits()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def fan_token(client):
    resp = client.post(
        "/api/auth/signup",
        json={"name": "Jahnavi", "email": "fan@example.com", "password": "password123"},
    )
    assert resp.status_code == 201
    return resp.get_json()["token"]


@pytest.fixture()
def admin_token(client):
    resp = client.post(
        "/api/auth/login",
        json={"email": "admin@krikbuzz.live", "password": "admin123"},
    )
    assert resp.status_code == 200
    return resp.get_json()["token"]
