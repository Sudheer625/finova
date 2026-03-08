from datetime import date, timedelta

from services.interest_service import (
    calculate_cycle_due,
    calculate_flat_interest,
    calculate_reducing_interest,
)


def add_months(source_date, months):
    month_index = source_date.month - 1 + months
    year = source_date.year + month_index // 12
    month = month_index % 12 + 1
    month_days = [
        31,
        29 if year % 4 == 0 and (year % 100 != 0 or year % 400 == 0) else 28,
        31,
        30,
        31,
        30,
        31,
        31,
        30,
        31,
        30,
        31,
    ]
    day = min(source_date.day, month_days[month - 1])
    return date(year, month, day)


def first_tuesday_on_or_after(source_date):
    # Tuesday is weekday index 1 (Mon=0, Tue=1, ...).
    days_ahead = (1 - source_date.weekday()) % 7
    return source_date + timedelta(days=days_ahead)


def first_month_start_on_or_after(source_date):
    if source_date.day == 1:
        return source_date
    next_month_base = add_months(source_date, 1)
    return date(next_month_base.year, next_month_base.month, 1)


def generate_payment_schedule(
    principal,
    interest_rate,
    interest_type,
    loan_type,
    duration,
    start_date,
):
    if duration <= 0:
        raise ValueError("Duration must be greater than zero")
    if principal <= 0:
        raise ValueError("Principal must be greater than zero")

    schedule = []
    principal_component = principal / duration
    remaining_balance = principal
    weekly_anchor_date = first_tuesday_on_or_after(start_date)
    monthly_anchor_date = first_month_start_on_or_after(start_date)

    for cycle in range(1, duration + 1):
        # Cycle due dates are computed from the loan start date using weekly/monthly increments.
        if loan_type == "weekly":
            due_date = weekly_anchor_date + timedelta(days=7 * (cycle - 1))
        elif loan_type == "monthly":
            due_date = add_months(monthly_anchor_date, cycle - 1)
        else:
            raise ValueError("Invalid loan type")

        if interest_type == "flat":
            interest = calculate_flat_interest(principal, interest_rate)
        elif interest_type == "reducing":
            interest = calculate_reducing_interest(remaining_balance, interest_rate)
        else:
            raise ValueError("Invalid interest type")

        due_amount = calculate_cycle_due(principal_component, interest)
        schedule.append(
            {
                "cycle_number": cycle,
                "due_date": due_date.isoformat(),
                "due_amount": due_amount,
                "paid_amount": 0.0,
                "remaining_amount": due_amount,
                "status": "pending",
            }
        )

        if interest_type == "reducing":
            remaining_balance = max(remaining_balance - principal_component, 0)

    return schedule
