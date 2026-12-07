"""Send Twilio's trial appointment reminder preset for a dose event."""
from base64 import b64encode
import json
import os
import re
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from flask import current_app


def normalize_phone(value):
    phone = re.sub(r'[\s().-]', '', value or '')
    if re.fullmatch(r'[2-9][0-9]{9}', phone):
        phone = '+1' + phone
    elif re.fullmatch(r'1[2-9][0-9]{9}', phone):
        phone = '+' + phone
    return phone if re.fullmatch(r'\+[1-9][0-9]{7,14}', phone) else None


def dose_sms_recipients(db, user_id, *, taken):
    if not os.environ.get('TWILIO_ACCOUNT_SID') or not os.environ.get('TWILIO_AUTH_TOKEN'):
        if taken:
            current_app.logger.info('Dose SMS skipped: Twilio credentials are missing from the Flask process.')
        return []
    user = db.execute('SELECT phone, guardian_phone FROM users WHERE id = ?', (user_id,)).fetchone()
    if user is None:
        return []
    numbers = [user['guardian_phone']] if taken else [user['phone'], user['guardian_phone']]
    return list(dict.fromkeys(phone for value in numbers if (phone := normalize_phone(value))))


def send_dose_sms(recipient):
    sid = os.environ['TWILIO_ACCOUNT_SID']
    token = os.environ['TWILIO_AUTH_TOKEN']
    try:
        trial_numbers = json.loads(os.environ.get('TWILIO_TRIAL_NUMBERS', '{}'))
    except ValueError:
        trial_numbers = None
    if not isinstance(trial_numbers, dict):
        current_app.logger.warning('Dose SMS skipped: TWILIO_TRIAL_NUMBERS must be a JSON object.')
        return
    sender = trial_numbers.get(recipient, os.environ.get('TWILIO_NUMBER', ''))
    sender = normalize_phone(sender) if isinstance(sender, str) else None
    if not sender:
        current_app.logger.warning('Dose SMS skipped: configure the assigned Twilio trial sender number.')
        return
    credentials = b64encode(f'{sid}:{token}'.encode()).decode('ascii')
    request = Request(
        f'https://api.twilio.com/2010-04-01/Accounts/{sid}/Messages.json',
        data=urlencode({'To': recipient, 'From': sender, 'Body': 'sms_appointment_reminders'}).encode(),
        headers={'Authorization': f'Basic {credentials}', 'Content-Type': 'application/x-www-form-urlencoded'},
    )
    try:
        with urlopen(request, timeout=10) as response:
            current_app.logger.info('Twilio accepted the dose SMS request (HTTP %s).', response.status)
    except HTTPError as error:
        details = {}
        with error:
            try:
                payload = json.loads(error.read(8192))
                if isinstance(payload, dict):
                    details = payload
            except (OSError, ValueError):
                pass
        provider_code = details.get('code')
        reason = details.get('message')
        if isinstance(reason, str):
            reason = reason.replace(token, '[redacted]').replace(sid, '[redacted]')
            reason = re.sub(r'\+?[0-9][0-9(). -]{6,}[0-9]', '[redacted]', reason)
            reason = ' '.join(reason.split())[:300]
        else:
            reason = 'unavailable'
        current_app.logger.warning(
            'Twilio dose SMS request failed (HTTP %s, Twilio code %s): %s',
            error.code, provider_code if type(provider_code) is int else 'unavailable', reason,
        )
    except OSError:
        current_app.logger.warning('Twilio dose SMS request failed before receiving an HTTP response.')
