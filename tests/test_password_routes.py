from werkzeug.security import check_password_hash
from database import get_db


def test_signup_password_is_securely_hashed(client, app):
    """
    Test that signup accepts a valid password
    and stores its securely hashed version.
    """

    signup_data = {
        "firstname": "TestUser",
        "email": "passwordtest@example.com",
        "phone_number": "4025550101",
        "password": "SecurePass123",
        "confirm_password": "SecurePass123"
    }

    response = client.post("/signup", data=signup_data)

    # Verify that signup redirects to the login page.
    assert response.status_code == 302

    # Retrieve the newly created user from the database.
    with app.app_context():
        db = get_db()
        user = db.execute(
            "SELECT * FROM users WHERE email = ?",
            ("passwordtest@example.com",)
        ).fetchone()

        # Verify that the user was successfully created.
        assert user is not None

        # Verify that the password was not stored as plain text.
        assert user["password_hash"] != "SecurePass123"

        # Verify that the stored hash matches the original password.
        assert check_password_hash(
            user["password_hash"], "SecurePass123"
        )

def test_signup_rejects_short_password(client, app):
    """
    Test that signup rejects passwords shorter than 8 characters.
    """

    signup_data = {
        "firstname": "TestUser",
        "email": "shortpassword@example.com",
        "phone_number": "4025550102",
        "password": "short",
        "confirm_password": "short"
    }

    response = client.post("/signup", data=signup_data)

    # Verify that the account was not created.
    with app.app_context():
        db = get_db()
        user = db.execute(
            "SELECT * FROM users WHERE email = ?",
            ("shortpassword@example.com",)
        ).fetchone()

        assert user is None


# Test 3 which tests the login() function
def test_login_with_correct_password(client):
    """
    Test that a registered user can log in with the correct password.
    """

    # First, create a user account.
    signup_data = {
        "firstname": "LoginUser",
        "email": "logintest@example.com",
        "phone_number": "4025550103",
        "password": "SecurePass123",
        "confirm_password": "SecurePass123"
    }

    client.post("/signup", data=signup_data)

    # Attempt to log in with the correct credentials.
    login_data = {
        "email": "logintest@example.com",
        "password": "SecurePass123"
    }

    response = client.post("/login", data=login_data)

    # Verify that login redirects to the dashboard.
    assert response.status_code == 302

    # Verify that the user's ID was saved in the session.
    with client.session_transaction() as session:
        assert "user_id" in session


# Test 4 which tests change_password()
def test_change_password_successfully(client, app):
    """
    Test that a logged-in user can successfully change their password.
    """

    # Create a user account.
    signup_data = {
        "firstname": "PasswordUser",
        "email": "changepassword@example.com",
        "phone_number": "4025550104",
        "password": "SecurePass123",
        "confirm_password": "SecurePass123"
    }

    client.post("/signup", data=signup_data)

    # Log in with the original password.
    client.post("/login", data={
        "email": "changepassword@example.com",
        "password": "SecurePass123"
    })

    # Submit the password change.
    response = client.post("/change-password", data={
        "current_password": "SecurePass123",
        "new_password": "NewSecurePass456",
        "confirm_password": "NewSecurePass456"
    })

    assert response.status_code == 200

    # Verify that the new password was saved correctly.
    with app.app_context():
        db = get_db()
        user = db.execute(
            "SELECT password_hash FROM users WHERE email = ?",
            ("changepassword@example.com",)
        ).fetchone()

        assert check_password_hash(
            user["password_hash"], "NewSecurePass456"
        )


# Test 5 which tests login_required()
def test_login_required_blocks_unauthenticated_users(client):
    """
    Test that users who are not logged in cannot access protected pages.
    """

    # Attempt to access the dashboard without logging in.
    response = client.get("/")

    # Verify that the user is redirected to the login page.
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/login")
