from werkzeug.security import generate_password_hash, check_password_hash
# Testing whether the account settings changes password in database
def test_userchange_password(client, db):

    old_password = 'oldpassword1'
    
    password_hash = generate_password_hash(old_password)
    
    db.execute("INSERT INTO users (first_name, email, phone, guardian_email, password_hash, created_at) VALUES (?, ?, ?, ?, ?, ?)",
        ('TestUser',
         'test@example.com',
         '123-456-7890',
         'guardianemail@outlook.com',
         password_hash,
         '2026-11-28 21:03:43'
         )
    )

    db.commit()
    
    user = db.execute(
        "SELECT * FROM users WHERE email = ?", ('test@example.com',)
        ).fetchone()
    
    with client.session_transaction() as session:
        session['user_id'] = user['id']
    
    response = client.post('/change-password', data={
        'current_password': 'oldpassword1',
        'new_password': 'newpassword2',
        'confirm_password': 'newpassword2'
        }
    )
    
    assert response.status_code == 200
    
    updated_user = db.execute("SELECT * FROM users WHERE id = ?", (user['id'],)).fetchone()

    assert check_password_hash(
        updated_user['password_hash'], 'newpassword2')
    
    assert not check_password_hash(
        updated_user['password_hash'], 'oldpassword1')    
    
#checks if password changer rejects new passwords that are the same as the old ones.
def test_new_vs_old(client, db):
    
    old_password = 'oldpassword1'
    
    password_hash = generate_password_hash(old_password)
    
    db.execute("INSERT INTO users (first_name, email, phone, guardian_email, password_hash, created_at) VALUES (?, ?, ?, ?, ?, ?)",
        ('TestUser',
         'test@example.com',
         '123-456-7890',
         'guardianemail@outlook.com',
         password_hash,
         '2026-11-28 21:03:43'
         )
    )

    db.commit()
    
    user = db.execute(
        "SELECT * FROM users WHERE email = ?", ('test@example.com',)
        ).fetchone()
    
    with client.session_transaction() as session:
        session['user_id'] = user['id']
    
    response = client.post('/change-password', data={
        'current_password': 'oldpassword1',
        'new_password': 'oldpassword1',
        'confirm_password': 'oldpassword1'
        }
    )
    
    assert response.status_code == 200
    
    assert b'New password must be different from current password.' in response.data
    
    updated_user = db.execute("SELECT * FROM users WHERE id = ?", (user['id'],)).fetchone()
    
    
    assert check_password_hash(
    updated_user['password_hash'], 'oldpassword1')

#if new password is less than eight characters
def test_lessthan_eight_characters(client, db):
    old_password = 'oldpassword1'
    
    password_hash = generate_password_hash(old_password)
    
    db.execute("INSERT INTO users (first_name, email, phone, guardian_email, password_hash, created_at) VALUES (?, ?, ?, ?, ?, ?)",
        ('TestUser',
         'test@example.com',
         '123-456-7890',
         'guardianemail@outlook.com',
         password_hash,
         '2026-11-28 21:03:43'
         )
    )

    db.commit()
    
    user = db.execute(
        "SELECT * FROM users WHERE email = ?", ('test@example.com',)
        ).fetchone()
    
    with client.session_transaction() as session:
        session['user_id'] = user['id']
    
    response = client.post('/change-password', data={
        'current_password': 'oldpassword1',
        'new_password': 'pass',
        'confirm_password': 'pass'
        }
    )
    
    assert response.status_code == 200
    
    assert b'Password must be at least 8 characters.' in response.data
    
    updated_user = db.execute("SELECT * FROM users WHERE id = ?", (user['id'],)).fetchone()
    
    
    assert check_password_hash(
    updated_user['password_hash'], 'oldpassword1')

#testing when the confirm and new passwords do not match
def test_newconfirm_do_not_match(client, db):
    old_password = 'oldpassword1'
    
    password_hash = generate_password_hash(old_password)
    
    db.execute("INSERT INTO users (first_name, email, phone, guardian_email, password_hash, created_at) VALUES (?, ?, ?, ?, ?, ?)",
        ('TestUser',
         'test@example.com',
         '123-456-7890',
         'guardianemail@outlook.com',
         password_hash,
         '2026-11-28 21:03:43'
         )
    )

    db.commit()
    
    user = db.execute(
        "SELECT * FROM users WHERE email = ?", ('test@example.com',)
        ).fetchone()
    
    with client.session_transaction() as session:
        session['user_id'] = user['id']
    
    response = client.post('/change-password', data={
        'current_password': 'oldpassword1',
        'new_password': 'newpassword2',
        'confirm_password': 'password2'
        }
    )
    
    assert response.status_code == 200
    
    assert b'New passwords do not match.' in response.data
    
    updated_user = db.execute("SELECT * FROM users WHERE id = ?", (user['id'],)).fetchone()
    
    
    assert check_password_hash(
    updated_user['password_hash'], 'oldpassword1')
    
#test to see if initial password is incorrect. 
def test_password_incorrect(client, db):
    old_password = 'oldpassword1'
    
    password_hash = generate_password_hash(old_password)
    
    db.execute("INSERT INTO users (first_name, email, phone, guardian_email, password_hash, created_at) VALUES (?, ?, ?, ?, ?, ?)",
        ('TestUser',
         'test@example.com',
         '123-456-7890',
         'guardianemail@outlook.com',
         password_hash,
         '2026-11-28 21:03:43'
         )
    )

    db.commit()
    
    user = db.execute(
        "SELECT * FROM users WHERE email = ?", ('test@example.com',)
        ).fetchone()
    
    with client.session_transaction() as session:
        session['user_id'] = user['id']
    
    response = client.post('/change-password', data={
        'current_password': 'password1',
        'new_password': 'newpassword2',
        'confirm_password': 'newpassword2'
        }
    )
    
    assert response.status_code == 200
    
    assert b'Current password is incorrect.' in response.data
    
    updated_user = db.execute("SELECT * FROM users WHERE id = ?", (user['id'],)).fetchone()
    
    
    assert check_password_hash(
    updated_user['password_hash'], 'oldpassword1')
    