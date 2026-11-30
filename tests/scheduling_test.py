from datetime import datetime, timezone
from unittest.mock import Mock

import scheduling


def test_next_due():
    # Test that next_due returns the correct timestamp for a given time and timezone.
    created_at = datetime(2026, 11, 30, 9, tzinfo=timezone.utc)
    expected_due = datetime(2026, 12, 1, 8, tzinfo=timezone.utc)

    due = scheduling.next_due(None, '08:00', 'UTC', created_at)

    assert due == int(expected_due.timestamp())


def test_overdue_text():
    # Test that overdue_text returns the correct string for a given number of seconds.
    assert scheduling.overdue_text(30) == 'Due less than a minute ago'
    assert scheduling.overdue_text(120) == 'Due 2 minutes ago'
    assert scheduling.overdue_text(3600) == 'Due 1 hour ago'
    assert scheduling.overdue_text(86400) == 'Due 1 day ago'


def test_save_dose():
    # Check that save_dose calls the mock database with the expected insert and values.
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


def test_save_elapsed_doses():
    # An upcoming dose keeps its due time and is not written to the database.
    db = Mock()
    medication = {'scheduled_at': 200, 'status': 'upcoming'}

    due = scheduling.save_elapsed_doses(db, medication, now=150)

    assert due == 200
    db.execute.assert_not_called()
