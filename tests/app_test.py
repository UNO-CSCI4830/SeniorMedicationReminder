import pytest
from werkzeug.security import generate_password_hash

# Testing whether the signup form is being submitted into the database
def test_usersignup_database(client, db):

    signup_table = {
        'firstname': 'Test',
        'email': 'test@example.com',
        'phone_number': '1234567890',
        'password': 'password123',
        'confirm_password': 'password123'
    }

    response = client.post('/signup', data=signup_table)
    assert response.status_code == 302

    user = db.execute("SELECT * FROM users WHERE email = 'test@example.com'").fetchone()

    assert user is not None
    assert user['first_name'] == 'Test'
    assert user['email'] == 'test@example.com'
    assert user['phone'] == '1234567890'
    assert user['password_hash'] != 'password123'

# Testing signup form for missing fields
@pytest.mark.parametrize("missing_field", ['firstname', 'email', 'phone_number', 'password', 'confirm_password'])
def test_missing_signup_information(client, db, missing_field):
    signup_table = {
        'firstname': 'Test',
        'email': 'test@example.com',
        'phone_number': '1234567890',
        'password': 'password123',
        'confirm_password': 'password123'
    }

    signup_table[missing_field] = ""
    response = client.post('/signup', data=signup_table)

    assert response.status_code == 200
    assert db.execute("SELECT * FROM users WHERE email = 'test@example.com'").fetchone() is None

    if missing_field == "confirm_password":
        assert b"Passwords do not match." in response.data
    else:
        assert b"Please fill in all required fields." in response.data

# Testing existing email reponse and that it doesn't overwrite original user in database
def test_duplicate_email(client, db):
    db.execute("INSERT INTO users (first_name, email, password_hash) VALUES (?, ?, ?)",
        ('TestUser', 'test@example.com', 'password321')
    )
    db.commit()

    signup_table = {
        'firstname': 'NewUser',
        'email': 'test@example.com',
        'phone_number': '1234567890',
        'password': 'password123',
        'confirm_password': 'password123'
    }

    response = client.post('/signup', data=signup_table)
    assert response.status_code == 200

    assert b"An account with that email already exists." in response.data
    user = db.execute("SELECT * FROM users WHERE email = 'test@example.com'").fetchone()
    assert user is not None
    assert user['first_name'] == 'TestUser'

# Testing Account deletion removes user and medications
def test_delete_account(client, db):
    password_hash = generate_password_hash("password123")
    cursor = db.execute(
        "INSERT INTO users (first_name, email, phone, password_hash) VALUES (?, ?, ?, ?)",
        ("TestUser", "test@example.com", "1234567890", password_hash),
    )
    user_id = cursor.lastrowid

    db.execute(
        """
        INSERT INTO medications (name, dose_amount, reminder_day, reminder_time, user_id)
        VALUES (?, ?, ?, ?, ?)
        """,
        ("Drugs", "50mg", "Monday", "1:00", user_id),
    )
    db.commit()

    with client.session_transaction() as sess:
        sess["user_id"] = user_id

    response = client.post("/delete-account", follow_redirects=True)
    assert response.status_code == 200
    assert response.request.path == "/login"
    assert b"Your account has been deleted." in response.data

    assert db.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone() is None
    assert db.execute("SELECT * FROM medications WHERE user_id = ?", (user_id,)).fetchone() is None