# Testing whether the account settings changes phone number in database
def test_userchange_phonenumber(client, db):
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
        "SELECT * FROM users WHERE phone = ?", ('123-456-7890',)
        ).fetchone()

    with client.session_transaction() as session:
        session['user_id'] = user['id']
    
    response = client.post('/update-phone', data={
        'phone_number': '789-012-3456'
        }
    )

    assert response.status_code == 200

    updated_user = db.execute("SELECT * FROM users WHERE id = ?", (user['id'],)).fetchone()

    assert updated_user['phone'] == '789-012-3456'

#tests if phonenumber is to short in length
def test_tooshort_phonenumber(client, db):
 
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
        "SELECT * FROM users WHERE phone = ?", ('123-456-7890',)
        ).fetchone()

    with client.session_transaction() as session:
        session['user_id'] = user['id']
        
    response = client.post('/update-phone', data={
        'phone_number': '1234'
        }
    )
    assert response.status_code == 200
    
    assert b'Please enter a valid phone number.' in response.data
    
    updated_user = db.execute("SELECT * FROM users WHERE id = ?", (user['id'],)).fetchone()
    
    assert updated_user['phone'] == '123-456-7890'
    
    
    