from datetime import datetime, timezone
from unittest.mock import Mock

import scheduling


def test_next_due():
    # Tests that a daily reminder rolls over to tomorrow after today's time passes.
    created_at = datetime(2026, 11, 30, 9, tzinfo=timezone.utc)
    expected_due = datetime(2026, 12, 1, 8, tzinfo=timezone.utc)

    due = scheduling.next_due(None, '08:00', 'UTC', created_at)

    assert due == int(expected_due.timestamp())

    # Tests that an upcoming daily reminder stays on the same day.
    expected_due = datetime(2026, 11, 30, 10, tzinfo=timezone.utc)
    assert scheduling.next_due(None, '10:00', 'UTC', created_at) == int(expected_due.timestamp())

    # Tests that a weekly reminder rolls over to next week after today's time passes.
    expected_due = datetime(2026, 12, 7, 8, tzinfo=timezone.utc)
    assert scheduling.next_due('Monday', '08:00', 'UTC', created_at) == int(expected_due.timestamp())


def test_overdue_text():
    # Tests that overdue_text formats seconds, minutes, hours, and days correctly.
    assert scheduling.overdue_text(30) == 'Due less than a minute ago'
    assert scheduling.overdue_text(59) == 'Due less than a minute ago'
    assert scheduling.overdue_text(60) == 'Due 1 minute ago'
    assert scheduling.overdue_text(120) == 'Due 2 minutes ago'
    assert scheduling.overdue_text(3600) == 'Due 1 hour ago'
    assert scheduling.overdue_text(86400) == 'Due 1 day ago'


def test_save_dose():
    # Tests that save_dose sends the expected insert and values for a taken dose.
    db = Mock()
    medication = {
        'user_id': 1,
        'id': 7,
        'reminder_timezone': 'UTC',
        'name': 'Example medication',
        'dose_amount': '1 tablet',
    }

    scheduling.save_dose(db, medication, due=100, taken=True, recorded_at=110)

    db.execute.assert_called_once()
    sql, values = db.execute.call_args.args
    assert 'INSERT INTO medication_history' in sql
    assert values == (1, 7, 100, 'UTC', 'Example medication', '1 tablet', True, 110)

    # Tests that a missed dose is sent with taken=False and no recorded time.
    db.reset_mock()
    scheduling.save_dose(db, medication, due=200, taken=False)

    db.execute.assert_called_once_with(
        sql, (1, 7, 200, 'UTC', 'Example medication', '1 tablet', False, None)
    )


def test_save_elapsed_doses():
    # Tests that an upcoming dose keeps its due time and is not written to the database.
    db = Mock()
    medication = {
        'user_id': 1,
        'id': 7,
        'reminder_timezone': 'UTC',
        'name': 'Example medication',
        'dose_amount': '1 tablet',
        'scheduled_at': 200,
        'status': 'upcoming',
        'reminder_frequency': 'once',
    }

    due = scheduling.save_elapsed_doses(db, medication, now=150)

    assert due == 200
    db.execute.assert_not_called()

    # Tests that the same untaken dose is recorded as missed after its due time passes.
    due = scheduling.save_elapsed_doses(db, medication, now=250)

    assert due == 200
    db.execute.assert_called_once()
    sql, values = db.execute.call_args.args
    assert 'INSERT INTO medication_history' in sql
    assert values == (1, 7, 200, 'UTC', 'Example medication', '1 tablet', False, None)
