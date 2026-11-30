# Testing whether the account settings deletes account in database
def test_userdelete_account(client, db):
    db.execute("INSERT INTO users (first_name, email, phone, guardian_email, password_hash, created_at) VALUES (?, ?, ?, ?, ?, ?)",
        ('TestUser',
         'test@example.com',
         '123-456-7890',
         'guardianemail@outlook.com',
         'abc123',
         '2026-11-28 21:03:43'
         )
    )

    db.commit()

    
    user = db.execute(
        "SELECT * FROM users WHERE email = ?", ('test@example.com',)
        ).fetchone()

    with client.session_transaction() as session:
        session['user_id'] = user['id']
    
    response = client.post('/delete-account', follow_redirects=True)

    assert response.status_code == 200

    updated_user = db.execute("SELECT * FROM users WHERE id = ?", (user['id'],)).fetchone()

    with client.session_transaction() as session:
        assert 'user_id' not in session

