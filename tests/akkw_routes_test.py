
from unittest.mock import Mock
import pytest
import routes


@pytest.fixture
def logged_in(client):
    with client.session_transaction() as session:
        session["user_id"] = 1
    return client


# Testing if a user can enter their profile page
def test_profile(logged_in, monkeypatch):
    template = Mock(return_value="Profile Page")
    monkeypatch.setattr(routes, "render_template", template)

    response = logged_in.get("/profile")

    assert response.status_code == 200
    template.assert_called_once_with("profile.html")


# Testing if a user can enter their account settings
@pytest.mark.parametrize("msg", [None, "success"])
def test_account_settings(logged_in, monkeypatch, msg):
    user = {"id": 1, "email": "test@example.com"}

    db = Mock()
    db.execute.return_value.fetchone.return_value = user
    monkeypatch.setattr(routes, "get_db", lambda: db)

    template = Mock(return_value="Account Settings")
    monkeypatch.setattr(routes, "render_template", template)

    path = "/account-settings"
    if msg:
        path += "?msg=" + msg

    response = logged_in.get(path)

    assert response.status_code == 200
    db.execute.assert_called_once_with(
        "SELECT * FROM users WHERE id = ?", (1,)
    )
    template.assert_called_once_with(
        "accountSetting.html", user=user, msg=msg
    )


# Testing if a user can log out
def test_logout(logged_in):
    response = logged_in.post("/logout")

    assert response.status_code == 302
    assert response.headers["Location"] == "/login"

    with logged_in.session_transaction() as session:
        assert len(session) == 0


# Testing if a user can enter their dashboard
@pytest.mark.parametrize("medications", [
    [],
    [{"id": 1, "name": "Test Medication"}]
])
def test_home(logged_in, monkeypatch, medications):
    states = Mock(return_value=medications)
    monkeypatch.setattr(routes, "medication_states", states)

    template = Mock(return_value="Dashboard")
    monkeypatch.setattr(routes, "render_template", template)

    response = logged_in.get("/")

    assert response.status_code == 200
    states.assert_called_once_with(1)
    template.assert_called_once_with(
        "index.html", medications=medications
    )


# Testing if users are redirected when not logged in
@pytest.mark.parametrize("method, path", [
    ("GET", "/profile"),
    ("GET", "/account-settings"),
    ("POST", "/logout"),
    ("GET", "/")
], ids=["profile", "account_settings", "logout", "home"])
def test_not_logged_in(client, method, path):
    response = client.open(path, method=method)

    assert response.status_code == 302
    assert response.headers["Location"] == "/login"
