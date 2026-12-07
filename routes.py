import re
from calendar import Calendar
from datetime import date, datetime, time, timedelta, timezone
from functools import wraps
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
from flask import Blueprint, abort, current_app, jsonify, redirect, render_template, request, url_for, session
from werkzeug.security import check_password_hash, generate_password_hash

from database import get_db
from caretaker_email import dose_email_recipients, send_dose_email
from dose_sms import dose_sms_recipients, normalize_phone, send_dose_sms
from scheduling import DAYS, medication_states, next_due, save_dose, save_elapsed_doses

main = Blueprint('main', __name__)

# Requires users to log in before accessing protected pages
def login_required(view):
    @wraps(view)
    def wrapped_view(**kwargs):
        if "user_id" not in session:
            return redirect(url_for("main.login"))
        return view(**kwargs)

    return wrapped_view

@main.post('/medications/<int:medication_id>/delete')
@login_required
def delete_medication(medication_id):
    db = get_db()
    user_id = session['user_id']
    db.execute('BEGIN IMMEDIATE')
    medication = db.execute('SELECT * FROM medications WHERE id = ? AND user_id = ?',
                            (medication_id, user_id)).fetchone()
    if medication is None:
        abort(404)
    save_elapsed_doses(db, medication, datetime.now(timezone.utc).timestamp())
    db.execute('DELETE FROM medications WHERE id = ? AND user_id = ?', (medication_id, user_id))
    db.commit()
    return redirect(url_for('main.home'), code=303)


@main.route('/')
@login_required
def home():
    return render_template('index.html', medications=medication_states(session['user_id']))

#Registration
@main.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        first_name = request.form.get("firstname", "").strip()
        email = request.form.get("email", "").strip().lower()
        phone_number = request.form.get("phone_number", "").strip()
        guardian_email = request.form.get("guardian_email", "").strip().lower()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        if not first_name or not email or not phone_number or not password:
            return render_template("signup.html", error="Please fill in all required fields.")

        if password != confirm_password:
            return render_template("signup.html", error="Passwords do not match.")

        if len(password) < 8:
            return render_template("signup.html", error="Password must be at least 8 characters.")
        if guardian_email:
            if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", guardian_email):
                return render_template("signup.html", error="Enter a valid guardian email.")

            if guardian_email == email:
                return render_template("signup.html", error="Guardian email must be different from your account email.")
        db = get_db()

        existing_user = db.execute(
            "SELECT id FROM users WHERE email = ?", (email,)
        ).fetchone()

        if existing_user:
            return render_template("signup.html", error="An account with that email already exists.")

        password_hash = generate_password_hash(password)

        db.execute(
            "INSERT INTO users (first_name, email, phone, password_hash, guardian_email) VALUES (?, ?, ?, ?, ?)",
            (first_name, email, phone_number, password_hash, guardian_email or None)
        )
        db.commit()

        return redirect(url_for("main.login"))

    return render_template("signup.html")


#Login
@main.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        db = get_db()

        user = db.execute(
            "SELECT * FROM users WHERE email = ?", (email,)
        ).fetchone()

        if user is None or not check_password_hash(user["password_hash"], password):
            return render_template(
                "login.html",
                error="Invalid email or password."
            )

        session["user_id"] = user["id"]
        session["user_name"] = user["first_name"]

        return redirect(url_for("main.home"))

    return render_template("login.html")

@main.post("/logout")
@login_required
def logout():
    session.clear()
    return redirect(url_for("main.login"))


@main.get('/schedule')
@login_required
def schedule():
    today = datetime.now(ZoneInfo(current_app.config['REMINDER_TIMEZONE'])).date()
    try:
        if 'date' in request.args:
            selected_day = date.fromisoformat(request.args['date'])
        elif 'month' in request.args:
            requested_month = datetime.strptime(request.args['month'], '%Y-%m').date()
            selected_day = today if requested_month == today.replace(day=1) else requested_month
        else:
            selected_day = today
    except ValueError:
        abort(400, description='Choose a valid calendar date or month.')
    month = selected_day.replace(day=1)
    if not 2 <= month.year <= 9998:
        abort(400, description='Choose a valid calendar year.')
    previous_month = month - timedelta(days=1)
    next_month = (month + timedelta(days=32)).replace(day=1)
    reminders = {}
    for medication in medication_states(session['user_id']):
        zone = ZoneInfo(medication['reminder_timezone'])
        scheduled = datetime.fromtimestamp(medication['scheduled_at'], zone).date()
        frequency = medication['reminder_frequency']
        if frequency == 'once':
            dates = [scheduled]
        else:
            created = datetime.fromisoformat(medication['created_at']).replace(tzinfo=timezone.utc)
            first_due = next_due(medication['reminder_day'], medication['reminder_time'], zone.key, created)
            first_day = datetime.fromtimestamp(first_due, zone).date()
            interval = 1 if frequency == 'daily' else 7
            offset = max(0, (month - first_day).days)
            first_in_month = first_day + timedelta(days=offset + (-offset % interval))
            dates = (first_in_month + timedelta(days=days)
                     for days in range(0, (next_month - first_in_month).days, interval))
        for day in dates:
            if month <= day < next_month:
                reminders.setdefault(day, []).append(medication)
    agenda = []
    for medication in reminders.get(selected_day, []):
        zone = ZoneInfo(medication['reminder_timezone'])
        occurrence = datetime.fromtimestamp(medication['scheduled_at'], zone)
        if occurrence.date() != selected_day:
            clock = time.fromisoformat(medication['reminder_time'])
            occurrence = datetime.combine(selected_day, clock, tzinfo=zone)
            occurrence = occurrence.astimezone(timezone.utc).astimezone(zone)
        agenda.append((occurrence, medication))
    agenda.sort(key=lambda entry: (entry[0].time(), entry[1]['name'].casefold()))
    previous_day = selected_day - timedelta(days=1)
    next_day = selected_day + timedelta(days=1)
    return render_template('schedule.html', month=month, today=today,
                           weeks=Calendar(firstweekday=6).monthdatescalendar(month.year, month.month),
                           previous_month=previous_month if previous_month.year >= 2 else None,
                           next_month=next_month if next_month.year <= 9998 else None,
                           previous_day=previous_day if previous_day.year >= 2 else None,
                           next_day=next_day if next_day.year <= 9998 else None,
                           selected_day=selected_day, agenda=agenda, reminders=reminders)


@main.get('/history')
@login_required
def history():
    user_id = session['user_id']
    medication_states(user_id)
    zone = ZoneInfo(current_app.config['REMINDER_TIMEZONE'])
    now = datetime.now(zone)
    days = request.args.get('days', 7, type=int)
    if days not in (7, 30):
        days = 7
    selected = request.args.get('medication', type=int)
    first_day = now.date() - timedelta(days=days - 1)
    start = datetime.combine(now.date() - timedelta(days=29), time.min, tzinfo=zone).timestamp()
    rows = get_db().execute('''
        SELECT * FROM medication_history
        WHERE user_id = ? AND scheduled_at BETWEEN ? AND ?
        ORDER BY scheduled_at DESC, name COLLATE NOCASE, medication_id
    ''', (user_id, start, now.timestamp()))
    groups = {}
    options = {}
    for row in rows:
        options.setdefault(row['medication_id'], row['name'])
        if selected is not None and row['medication_id'] != selected:
            continue
        scheduled = datetime.fromtimestamp(row['scheduled_at'], zone)
        if scheduled.date() < first_day:
            continue
        recorded = datetime.fromtimestamp(row['recorded_at'], zone) if row['recorded_at'] is not None else None
        groups.setdefault(scheduled.date(), []).append((row, scheduled, recorded))
    return render_template('history.html', groups=groups, days=days, selected=selected,
                           options=sorted(options.items(), key=lambda item: item[1].casefold()))


@main.get('/api/medications/statuses')
@login_required
def medication_statuses():
    response = jsonify([{'id': item['id'], 'status': item['status'], 'late_label': item['late_label'], 'scheduled_at': item['scheduled_at']} for item in medication_states(session['user_id'])])
    response.headers['Cache-Control'] = 'no-store'
    return response


@main.post('/api/medications')
@main.patch('/api/medications/<int:medication_id>')
@login_required
def add_medication(medication_id=None):
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify(error='Please submit medication details as JSON.'), 400
    name = data.get('name')
    if not isinstance(name, str) or not name.strip() or len(name.strip()) > 200:
        return jsonify(error='Medication name is required and must be at most 200 characters.'), 400
    dose = data.get('dose_amount')
    if not isinstance(dose, str) or not dose.strip() or len(dose.strip()) > 200:
        return jsonify(error='Amount per reminder is required and must be at most 200 characters.'), 400
    frequency = data.get('reminder_frequency', 'once')
    if frequency not in ('once', 'daily', 'weekly'):
        return jsonify(error='Choose a valid reminder frequency.'), 400
    day = data.get('reminder_day')
    if frequency != 'daily' and day not in DAYS:
        return jsonify(error='Choose a valid day of the week.'), 400
    time = data.get('reminder_time')
    if not isinstance(time, str) or not re.fullmatch(r'(?:[01][0-9]|2[0-3]):[0-5][0-9]', time):
        return jsonify(error='Enter a valid reminder time.'), 400
    db = get_db()
    user_id = session['user_id']
    existing = None
    if medication_id is not None:
        db.execute('BEGIN IMMEDIATE')
        existing = db.execute(
            'SELECT * FROM medications WHERE id = ? AND user_id = ?', (medication_id, user_id)
        ).fetchone()
        if existing is None:
            return jsonify(error='This medication no longer exists.'), 404
    default_zone = existing['reminder_timezone'] if existing else current_app.config['REMINDER_TIMEZONE']
    zone = data.get('reminder_timezone', default_zone)
    try:
        if not isinstance(zone, str):
            raise ValueError()
        ZoneInfo(zone)
    except (ZoneInfoNotFoundError, ValueError):
        return jsonify(error='Choose a valid reminder timezone.'), 400
    now = datetime.now(timezone.utc)
    if existing:
        save_elapsed_doses(db, existing, now.timestamp())
    if (existing and existing['reminder_frequency'] == frequency
            and existing['reminder_time'] == time and existing['reminder_timezone'] == zone
            and (frequency == 'daily' or existing['reminder_day'] == day)):
        db.execute('UPDATE medications SET name = ?, dose_amount = ? WHERE id = ? AND user_id = ?',
                   (name.strip(), dose.strip(), medication_id, user_id))
        db.commit()
        return jsonify(id=medication_id, status=existing['status'])

    due = next_due(None if frequency == 'daily' else day, time, zone, now)
    if frequency == 'daily':
        day = DAYS[datetime.fromtimestamp(due, ZoneInfo(zone)).weekday()]
    values = (name.strip(), dose.strip(), day, time, due, zone, frequency)
    if existing:
        status = 'taken' if existing['status'] == 'taken' and existing['scheduled_at'] == due else 'upcoming'
        db.execute('''
            UPDATE medications
            SET name = ?, dose_amount = ?, reminder_day = ?, reminder_time = ?,
                scheduled_at = ?, reminder_timezone = ?, reminder_frequency = ?,
                status = ?, created_at = ?
            WHERE id = ? AND user_id = ?
        ''', (*values, status, now.strftime('%Y-%m-%d %H:%M:%S'), medication_id, user_id))
        db.commit()
        return jsonify(id=medication_id, status=status)

    # Keep IDs distinct from medications that survive only in history.
    cursor = db.execute(
        'INSERT INTO medications (id, name, dose_amount, reminder_day, reminder_time, scheduled_at, '
        'reminder_timezone, reminder_frequency, user_id) VALUES ('
        'MAX(COALESCE((SELECT MAX(id) FROM medications), 0), '
        'COALESCE((SELECT MAX(medication_id) FROM medication_history), 0)) + 1, ?, ?, ?, ?, ?, ?, ?, ?)',
        (*values, user_id),
    )
    db.commit()
    return jsonify(id=cursor.lastrowid, status='upcoming'), 201


@main.post('/medications/<int:medication_id>/status')
@login_required
def update_status(medication_id):
    status = request.form.get('status')
    if status != 'taken':
        abort(400, description='Use Mark as taken to confirm this medication.')
    db = get_db()
    user_id = session['user_id']
    db.execute('BEGIN IMMEDIATE')
    medication = db.execute('SELECT * FROM medications WHERE id = ? AND user_id = ?',
                            (medication_id, user_id)).fetchone()
    if medication is None:
        abort(404)
    expected = request.form.get('scheduled_at')
    if expected is not None and expected != str(medication['scheduled_at']):
        abort(409, description='This reminder has changed. Return to the dashboard and check the scheduled dose.')
    newly_taken = medication['status'] != 'taken'
    if newly_taken:
        recorded_at = int(datetime.now(timezone.utc).timestamp())
        save_dose(db, medication, medication['scheduled_at'], True, recorded_at)
        db.execute('UPDATE medications SET status = ? WHERE id = ? AND user_id = ?', (status, medication_id, user_id))
    db.commit()
    if newly_taken:
        for recipient, account_label in dose_email_recipients(db, user_id, taken=True):
            send_dose_email(recipient, account_label, medication['name'],
                            medication['scheduled_at'], medication['reminder_timezone'], taken=True)
        for recipient in dose_sms_recipients(db, user_id, taken=True):
            send_dose_sms(recipient)
    return redirect(url_for('main.home'), code=303)

#routes to profile page
@main.route("/profile")
@login_required
def profile():
    return render_template("profile.html")

#routes to account setting
@main.route("/account-settings")
@login_required
def account_settings():
    db = get_db()
    user = db.execute("SELECT * FROM users WHERE id = ?", (session['user_id'],)
        ).fetchone()

    msg_type = request.args.get("msg")

    return render_template("accountSetting.html", user=user, msg=msg_type)

#routes to delete account
@main.route("/delete-account", methods=["POST"])
@login_required
def delete_account():
    db = get_db()

    user_id = session["user_id"]
    db.execute("DELETE FROM medications WHERE user_id = ?", (user_id,))
    db.execute("DELETE FROM users WHERE id = ?", (user_id,))
    db.commit()

    session.clear()

    return redirect(url_for("main.login", msg="Your account has been deleted."))

# allows user to change password
@main.route("/change-password", methods=["POST"])
@login_required
def change_password():

    current_password = request.form.get("current_password", "")
    new_password = request.form.get("new_password", "")
    confirm_password = request.form.get("confirm_password", "")

    if not current_password or not new_password or not confirm_password:
        return render_template("accountSetting.html", error="Please fill in all required fields.")

    db = get_db()
    user = db.execute("SELECT password_hash FROM users WHERE id = ?", (session["user_id"],)
        ).fetchone()

    if not user or not check_password_hash(user["password_hash"], current_password):
        return render_template("accountSetting.html", error="Current password is incorrect.")
    
    if current_password == new_password:
        return render_template("accountSetting.html", error="New password must be different from current password.")

    if len(new_password) < 8:
        return render_template("accountSetting.html", error="Password must be at least 8 characters.")

    if new_password != confirm_password:
        return render_template("accountSetting.html", error="New passwords do not match.")


    new_hash = generate_password_hash(new_password)
    db.execute("UPDATE users SET password_hash = ? WHERE id = ?", (new_hash, session["user_id"])
        )
    db.commit()

    return render_template("accountSetting.html", success="Password updated!")

#routes add guardian email
@main.route("/update-guardian-email", methods=["POST"])
@login_required
def update_guardian_email():
    guardian_email = request.form.get("guardian_email", "").strip().lower()

    db = get_db()
    user = db.execute(
        "SELECT * FROM users WHERE id = ?", (session["user_id"],)).fetchone()

    if not guardian_email:
        return render_template(
            "accountSetting.html", user=user, guardian_error="Please fill in all required fields.")

    if user and guardian_email == user["email"].lower():
        return render_template(
            "accountSetting.html", user=user, guardian_error="Guardian email must be different from your account email.")

    db.execute(
        "UPDATE users SET guardian_email = ? WHERE id = ?",
        (guardian_email, session["user_id"]))
    db.commit()

    user = db.execute(
        "SELECT * FROM users WHERE id = ?", (session["user_id"],)).fetchone()

    return render_template(
        "accountSetting.html", user=user, guardian_success="Guardian email updated!")

@main.post('/update-guardian-phone')
@login_required
def update_guardian_phone():
    value = request.form.get('guardian_phone', '').strip()
    phone = normalize_phone(value)
    db = get_db()
    user_id = session['user_id']
    user = db.execute('SELECT * FROM users WHERE id = ?', (user_id,)).fetchone()
    if value and not phone:
        return render_template('accountSetting.html', user=user,
                               guardian_phone_error='Enter a valid number with country code, such as +14025550123.'), 400
    db.execute('UPDATE users SET guardian_phone = ? WHERE id = ?', (phone, user_id))
    db.commit()
    return redirect(url_for('main.account_settings'), code=303)


#routes add phone number
@main.route("/update-phone", methods=["POST"])
@login_required
def update_phone():
    phone = request.form.get("phone_number", "").strip()

    db = get_db()
    user = db.execute(
        "SELECT * FROM users WHERE id = ?", (session["user_id"],)).fetchone()

    if not phone:
        return render_template("accountSetting.html", user=user, phone_error="Please fill in all required fields.")

    if len(phone) < 10:
        return render_template("accountSetting.html", user=user, phone_error="Please enter a valid phone number.")

    existing_phone = db.execute(
        "SELECT id FROM users WHERE phone = ? AND id != ?",
        (phone, session["user_id"])).fetchone()

    if existing_phone:
        return render_template("accountSetting.html", user=user, phone_error="An account with that phone number already exists.")

    db.execute(
        "UPDATE users SET phone = ? WHERE id = ?",
        (phone, session["user_id"]))
    db.commit()

    user = db.execute(
        "SELECT * FROM users WHERE id = ?", (session["user_id"],)).fetchone()

    return render_template("accountSetting.html", user=user, phone_success="Phone number updated!")
