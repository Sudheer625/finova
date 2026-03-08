from datetime import date

import pytest

import models
from services.payment_service import record_payment
from services.schedule_generator import generate_payment_schedule


def seed_customer_with_schedule():
    payload = {
        "name": "Rahul",
        "phone": "+919876543210",
        "principal_amount": 1000.0,
        "interest_rate": 10.0,
        "interest_type": "flat",
        "loan_type": "weekly",
        "duration": 2,
        "start_date": date.today().isoformat(),
    }
    customer_id = models.create_customer(payload)
    schedule_rows = generate_payment_schedule(
        principal=payload["principal_amount"],
        interest_rate=payload["interest_rate"],
        interest_type=payload["interest_type"],
        loan_type=payload["loan_type"],
        duration=payload["duration"],
        start_date=date.fromisoformat(payload["start_date"]),
    )
    models.create_payment_schedule(customer_id, schedule_rows)
    total_due = sum(row["due_amount"] for row in schedule_rows)
    models.add_ledger_entry(
        customer_id=customer_id,
        entry_date=date.today().isoformat(),
        given_amount=payload["principal_amount"],
        paid_amount=0,
        balance=total_due,
        remarks="Loan disbursed",
    )
    return customer_id


def test_partial_payment_carries_to_next_cycle(app):
    with app.app_context():
        customer_id = seed_customer_with_schedule()
        schedule = models.get_customer_schedule(customer_id)

        first_cycle = schedule[0]
        result = record_payment(
            customer_id=customer_id,
            schedule_id=first_cycle["id"],
            payment_amount=300.0,
            payment_date=date.today(),
            remarks="Partial payment",
        )

        updated_schedule = models.get_customer_schedule(customer_id)
        updated_first = models.get_schedule(first_cycle["id"], customer_id)
        second_cycle = updated_schedule[1]
        ledger = models.get_ledger_entries(customer_id)

        assert result["status"] == "carried"
        assert updated_first["remaining_amount"] == 300.0
        assert second_cycle["due_amount"] == 900.0
        assert second_cycle["remaining_amount"] == 900.0
        assert ledger[-1]["paid_amount"] == 300.0
        assert ledger[-1]["balance"] == 900.0


def test_payment_rejects_negative_amount(app):
    with app.app_context():
        customer_id = seed_customer_with_schedule()
        first_cycle = models.get_customer_schedule(customer_id)[0]

        with pytest.raises(ValueError):
            record_payment(customer_id, first_cycle["id"], -5, payment_date=date.today())


def test_payment_rejects_overpayment_for_cycle(app):
    with app.app_context():
        customer_id = seed_customer_with_schedule()
        first_cycle = models.get_customer_schedule(customer_id)[0]

        with pytest.raises(ValueError):
            record_payment(customer_id, first_cycle["id"], 700, payment_date=date.today())
