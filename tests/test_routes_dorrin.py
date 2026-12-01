import pytest
from app import create_app


@pytest.fixture
def client(tmp_path):
    app = create_app({
        "TESTING": True,
        "DATABASE": str(tmp_path / "test.sqlite3"),
    })
    with app.test_client() as client:
        yield client


def test_home_redirects_to_login_when_logged_out(client):
    response = client.get("/")
    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


def test_login_page_loads_with_fields(client):
    response = client.get("/login")
    assert response.status_code == 200
    assert b"email" in response.data.lower()
    assert b"password" in response.data.lower()


def test_signup_page_loads_with_fields(client):
    response = client.get("/signup")
    assert response.status_code == 200
    assert b'name="firstname"' in response.data
    assert b'name="email"' in response.data


def test_logout_clears_session_when_logged_in(client):
    with client.session_transaction() as sess:
        sess["user_id"] = 1
    response = client.post("/logout")
    assert response.status_code == 302
    assert "/login" in response.headers["Location"]
    with client.session_transaction() as sess:
        assert "user_id" not in sess