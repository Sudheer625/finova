from datetime import date

import pytest

from services.schedule_generator import generate_payment_schedule


def test_weekly_schedule_generation():
    schedule = generate_payment_schedule(
        principal=1000,
        interest_rate=5,
        interest_type="flat",
        loan_type="weekly",
        duration=3,
        start_date=date(2026, 1, 1),
    )

    assert len(schedule) == 3
    assert schedule[0]["due_date"] == "2026-01-06"
    assert schedule[1]["due_date"] == "2026-01-13"
    assert schedule[2]["cycle_number"] == 3


def test_monthly_schedule_generation_handles_month_end():
    schedule = generate_payment_schedule(
        principal=1200,
        interest_rate=5,
        interest_type="flat",
        loan_type="monthly",
        duration=2,
        start_date=date(2026, 1, 31),
    )

    assert schedule[0]["due_date"] == "2026-02-01"
    assert schedule[1]["due_date"] == "2026-03-01"


def test_monthly_schedule_starts_at_month_start_for_mid_month_loan():
    schedule = generate_payment_schedule(
        principal=1200,
        interest_rate=5,
        interest_type="flat",
        loan_type="monthly",
        duration=2,
        start_date=date(2026, 1, 18),
    )

    assert schedule[0]["due_date"] == "2026-02-01"
    assert schedule[1]["due_date"] == "2026-03-01"


def test_weekly_schedule_starts_from_tuesday_for_sunday_loan():
    schedule = generate_payment_schedule(
        principal=1000,
        interest_rate=5,
        interest_type="flat",
        loan_type="weekly",
        duration=2,
        start_date=date(2026, 1, 4),  # Sunday
    )
    assert schedule[0]["due_date"] == "2026-01-06"  # Tuesday
    assert schedule[1]["due_date"] == "2026-01-13"


def test_schedule_generation_invalid_duration():
    with pytest.raises(ValueError):
        generate_payment_schedule(
            principal=1000,
            interest_rate=5,
            interest_type="flat",
            loan_type="weekly",
            duration=0,
            start_date=date(2026, 1, 1),
        )
