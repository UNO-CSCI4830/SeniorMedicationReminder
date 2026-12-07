"""Track the current scheduled occurrence for each medication."""
from datetime import datetime, timedelta, timezone
import time
from zoneinfo import ZoneInfo

from database import get_db
from caretaker_email import MISSED_GRACE_SECONDS, dose_email_recipients, send_dose_email
from dose_sms import dose_sms_recipients, send_dose_sms

DAYS = ('Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday')


def next_due(day, clock, timezone_name, created_at):
    zone = ZoneInfo(timezone_name)
    local = created_at.astimezone(zone)
    hour, minute = map(int, clock.split(':'))
    date = local.date()
    if day is not None:
        date += timedelta(days=(DAYS.index(day) - local.weekday()) % 7)
    due = datetime(date.year, date.month, date.day, hour, minute, tzinfo=zone)
    # Resolve nonexistent spring-forward times by normalizing through UTC.
    due = due.astimezone(timezone.utc).astimezone(zone)
    if due.timestamp() < created_at.timestamp():
        date += timedelta(days=1 if day is None else 7)
        due = datetime(date.year, date.month, date.day, hour, minute, tzinfo=zone)
    return int(due.timestamp())


def overdue_text(seconds):
    if seconds < 60:
        return 'Due less than a minute ago'
    if seconds < 3600:
        amount, unit = int(seconds // 60), 'minute'
    elif seconds < 86400:
        amount, unit = int(seconds // 3600), 'hour'
    else:
        amount, unit = int(seconds // 86400), 'day'
    return f'Due {amount} {unit}{"s" if amount != 1 else ""} ago'


def claim_missed_alerts(db, user_id, now, *, sms=False):
    attempt_column = 'missed_sms_attempted' if sms else 'missed_email_attempted'
    return db.execute(f'''
        UPDATE medication_history
        SET {attempt_column} = 1
        WHERE user_id = ? AND taken = 0 AND {attempt_column} = 0
          AND scheduled_at <= ?
          AND (medication_id, scheduled_at) IN (
              SELECT id, scheduled_at FROM medications
              WHERE user_id = ? AND status = 'missed'
          )
        RETURNING name, scheduled_at, reminder_timezone
    ''', (user_id, now - MISSED_GRACE_SECONDS, user_id)).fetchall()


def medication_states(user_id):
    now = time.time()
    db = get_db()
    db.execute('BEGIN IMMEDIATE')
    for row in db.execute('SELECT * FROM medications WHERE user_id = ?', (user_id,)).fetchall():
        due = save_elapsed_doses(db, row, now)
        if due != row['scheduled_at']:
            db.execute("UPDATE medications SET scheduled_at = ?, status = 'missed' WHERE id = ?", (due, row['id']))
    db.execute("UPDATE medications SET status = 'missed' WHERE user_id = ? AND status = 'upcoming' AND scheduled_at <= ?", (user_id, now))
    recipients = dose_email_recipients(db, user_id, taken=False)
    phone_numbers = dose_sms_recipients(db, user_id, taken=False)
    missed_doses = claim_missed_alerts(db, user_id, now) if recipients else []
    missed_sms_doses = claim_missed_alerts(db, user_id, now, sms=True) if phone_numbers else []
    db.commit()
    for dose in missed_doses:
        for recipient, account_label in recipients:
            send_dose_email(recipient, account_label, dose['name'],
                            dose['scheduled_at'], dose['reminder_timezone'], taken=False)
    for _ in missed_sms_doses:
        for phone in phone_numbers:
            send_dose_sms(phone)
    medications = []
    for row in db.execute('SELECT * FROM medications WHERE user_id = ? ORDER BY id DESC', (user_id,)).fetchall():
        medication = dict(row)
        local = datetime.fromtimestamp(row['scheduled_at'], ZoneInfo(row['reminder_timezone']))
        medication['scheduled_time'] = local.strftime('%I:%M %p').lstrip('0')
        medication['scheduled_iso'] = local.isoformat()
        medication['scheduled_label'] = local.strftime('%a, %b %d at ') + medication['scheduled_time'] + local.strftime(' %Z')
        medication['late_label'] = overdue_text(max(0, now - row['scheduled_at'])) if row['status'] == 'missed' else ''
        medications.append(medication)
    return medications


def save_dose(db, medication, due, taken, recorded_at=None):
    db.execute('''
        INSERT INTO medication_history (
            user_id, medication_id, scheduled_at, reminder_timezone,
            name, dose_amount, taken, recorded_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT (user_id, medication_id, scheduled_at) DO UPDATE
        SET taken = excluded.taken, recorded_at = excluded.recorded_at
        WHERE medication_history.taken = 0 AND excluded.taken = 1
    ''', (medication['user_id'], medication['id'], due, medication['reminder_timezone'],
          medication['name'], medication['dose_amount'], taken, recorded_at))


def save_elapsed_doses(db, medication, now):
    """Snapshot elapsed doses and return the most recent scheduled occurrence."""
    due = medication['scheduled_at']
    taken = medication['status'] == 'taken'
    if due > now:
        if taken:
            save_dose(db, medication, due, taken)
        return due

    save_dose(db, medication, due, taken)
    frequency = medication['reminder_frequency']
    if frequency == 'once':
        return due

    zone = ZoneInfo(medication['reminder_timezone'])
    day = datetime.fromtimestamp(due, zone).date()
    interval = timedelta(days=1 if frequency == 'daily' else 7)
    while True:
        day += interval
        midnight = datetime.combine(day, datetime.min.time(), tzinfo=zone)
        next_occurrence = next_due(None, medication['reminder_time'], zone.key, midnight)
        if next_occurrence > now:
            return due
        due = next_occurrence
        save_dose(db, medication, due, False)
