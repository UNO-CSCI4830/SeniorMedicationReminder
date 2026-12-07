"""Send email notifications for saved dose events."""
from datetime import datetime
import json
import os
from pathlib import Path
import re
import subprocess
from zoneinfo import ZoneInfo

from flask import current_app


SENDER = Path(__file__).resolve().parent / 'static' / 'js' / 'Email&SMS' / 'nodemailer' / 'send_caretaker_email.cjs'
MISSED_GRACE_SECONDS = 5 * 60


def dose_email_recipients(db, user_id, *, taken):
    if not os.environ.get('EMAIL_USER') or not os.environ.get('EMAIL_PASS'):
        return []
    user = db.execute('SELECT first_name, email, guardian_email FROM users WHERE id = ?', (user_id,)).fetchone()
    if not user:
        return []
    account_label = f"{user['first_name']} ({user['email']})"
    addresses = {} if taken else {user['email']: None}
    addresses.setdefault(user['guardian_email'], account_label)
    return [
        (address, label) for address, label in addresses.items()
        if address and re.fullmatch(r'[^@\s,;<>"]+@[^@\s,;<>"]+\.[^@\s,;<>"]+', address)
    ]


def send_dose_email(recipient, account_label, medication_name, scheduled_at, timezone_name, *, taken):
    scheduled = datetime.fromtimestamp(scheduled_at, ZoneInfo(timezone_name))
    label = scheduled.strftime('%a, %b %d at %I:%M %p %Z')
    subject = 'Dose marked as taken' if taken else 'Scheduled dose still unconfirmed'
    status = 'was marked as taken' if taken else 'has not been marked as taken'
    if account_label:
        body = f'For: {account_label}\nMedication: {medication_name}\nScheduled: {label}\n\nThis dose {status}.'
    else:
        body = f'Your {medication_name} dose scheduled for {label} {status}.'
    try:
        subprocess.run(
            ['node', str(SENDER)],
            input=json.dumps({'recipient': recipient, 'subject': subject, 'body': body}),
            text=True,
            capture_output=True,
            timeout=10,
            check=True,
        )
    except (OSError, subprocess.SubprocessError):
        current_app.logger.warning('Could not send email for a %s dose.', 'taken' if taken else 'missed')
