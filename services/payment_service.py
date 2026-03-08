from datetime import date

import models
from flask_babel import gettext as _


def record_payment(customer_id, schedule_id, payment_amount, payment_date=None, remarks=""):
    if payment_amount <= 0:
        raise ValueError(_("Payment amount must be greater than zero"))

    schedule_row = models.get_schedule(schedule_id, customer_id)
    if not schedule_row:
        raise ValueError(_("Schedule record not found"))

    if schedule_row["status"] in {"paid", "carried"}:
        raise ValueError(_("This cycle is already closed"))

    outstanding = max(float(schedule_row["remaining_amount"]), 0.0)
    if payment_amount > outstanding:
        raise ValueError(_("Payment cannot exceed outstanding amount for this cycle"))

    new_paid = round(float(schedule_row["paid_amount"]) + payment_amount, 2)
    remaining = round(outstanding - payment_amount, 2)

    if remaining == 0:
        new_status = "paid"
    else:
        # Partial dues are rolled to the next cycle so collection pressure moves forward.
        next_cycle = models.get_next_schedule(customer_id, schedule_row["cycle_number"])
        if next_cycle:
            models.increment_schedule_due(next_cycle["id"], remaining)
            new_status = "carried"
        else:
            new_status = "overdue" if schedule_row["due_date"] < (payment_date or date.today()).isoformat() else "pending"

    models.update_schedule_payment(schedule_id, new_paid, remaining, new_status)

    latest_balance = models.get_latest_balance(customer_id)
    new_balance = round(max(latest_balance - payment_amount, 0), 2)
    models.add_ledger_entry(
        customer_id=customer_id,
        entry_date=(payment_date or date.today()).isoformat(),
        given_amount=0,
        paid_amount=payment_amount,
        balance=new_balance,
        remarks=remarks
        or _("Payment for cycle %(cycle)s", cycle=schedule_row["cycle_number"]),
    )

    return {
        "schedule_id": schedule_id,
        "paid_amount": payment_amount,
        "remaining": remaining,
        "status": new_status,
        "balance": new_balance,
    }
