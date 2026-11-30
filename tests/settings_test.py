import pytest

# Testing whether the account settings changes guardian email in database
def test_userchange_guardianemail(client, db):
    db.execute("INSERT INTO users (first_name, email, phone, guardian_email, password_hash, created_at) VALUES (?, ?, ?, ?, ?, ?)",
        ('TestUser',
         'test@example.com',
         '123-456-7890',
         'oldguardianemail@outlook.com',
         'abc123',
         '2026-11-28 21:03:43'
         )
    )

    db.commit()

    
    user = db.execute(
        "SELECT * FROM users WHERE guardian_email = ?", ('oldguardianemail@outlook.com',)
        ).fetchone()

    with client.session_transaction() as session:
        session['user_id'] = user['id']
    
    response = client.post('/update-guardian-email', data={
        'guardian_email': 'newguardian@outlook.com'
        }
    )

    assert response.status_code == 200

    updated_user = db.execute("SELECT * FROM users WHERE id = ?", (user['id'],)).fetchone()

    assert updated_user['guardian_email'] == 'newguardian@outlook.com'

# Testing whether the account settings changes guardian email to lowercase in database
def test_userchange_guardianemail_lowercase(client, db):
    db.execute("INSERT INTO users (first_name, email, phone, guardian_email, password_hash, created_at) VALUES (?, ?, ?, ?, ?, ?)",
        ('TestUser',
         'test@example.com',
         '123-456-7890',
         'oldguardianemail@outlook.com',
         'abc123',
         '2026-11-28 21:03:43'
         )
    )
    
    db.commit()
    
    user = db.execute(
        "SELECT * FROM users WHERE guardian_email = ?",
        ('oldguardianemail@outlook.com',)
    ).fetchone()
    
    with client.session_transaction() as session:
        session['user_id'] = user['id']
    
    response = client.post('/update-guardian-email', data={
        'guardian_email': 'NEWGUARDIAN@OUTLOOK.COM'
        }
    )
    assert response.status_code == 200
    
    updated_user = db.execute("SELECT * FROM users WHERE id = ?", (user['id'],)).fetchone()

    assert updated_user['guardian_email'] == 'newguardian@outlook.com'
    
    
