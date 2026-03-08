import re
from datetime import datetime

from flask_babel import gettext as _

PHONE_PATTERN = re.compile(r"^\+?[0-9]{10,15}$")


def parse_date(value):
    return datetime.strptime(value, "%Y-%m-%d").date()


def is_valid_phone(phone):
    return bool(PHONE_PATTERN.match(phone or ""))


def validate_customer_form(form_data):
    errors = []
    payload = {}

    name = (form_data.get("name") or "").strip()
    phone = (form_data.get("phone") or "").strip()
    loan_type = (form_data.get("loan_type") or "").strip().lower()
    interest_type = (form_data.get("interest_type") or "").strip().lower()

    if not name:
        errors.append(_("Customer name is required"))

    if not is_valid_phone(phone):
        errors.append(_("Phone must be 10 to 15 digits (optional + prefix)"))

    try:
        principal_amount = float(form_data.get("principal_amount", 0))
        if principal_amount <= 0:
            errors.append(_("Principal amount must be positive"))
    except (TypeError, ValueError):
        errors.append(_("Principal amount is invalid"))
        principal_amount = 0

    try:
        interest_rate = float(form_data.get("interest_rate", 0))
        if interest_rate < 0 or interest_rate > 100:
            errors.append(_("Interest rate must be between 0 and 100"))
    except (TypeError, ValueError):
        errors.append(_("Interest rate is invalid"))
        interest_rate = 0

    try:
        duration = int(form_data.get("duration", 0))
        if duration <= 0:
            errors.append(_("Duration must be greater than zero"))
    except (TypeError, ValueError):
        errors.append(_("Duration is invalid"))
        duration = 0

    start_date_raw = (form_data.get("start_date") or "").strip()
    try:
        start_date_obj = parse_date(start_date_raw)
    except (ValueError, TypeError):
        errors.append(_("Start date is invalid"))
        start_date_obj = None

    if loan_type not in {"weekly", "monthly"}:
        errors.append(_("Loan type must be Weekly or Monthly"))

    if interest_type not in {"flat", "reducing"}:
        errors.append(_("Interest model must be Flat or Reducing"))

    payload.update(
        {
            "name": name,
            "phone": phone,
            "principal_amount": principal_amount,
            "interest_rate": interest_rate,
            "loan_type": loan_type,
            "interest_type": interest_type,
            "duration": duration,
            "start_date": start_date_obj.isoformat() if start_date_obj else "",
        }
    )

    return payload, errors


def validate_payment_amount(raw_amount):
    try:
        amount = float(raw_amount)
    except (TypeError, ValueError):
        return None, _("Payment amount is invalid")

    if amount <= 0:
        return None, _("Payment amount must be greater than zero")

    return amount, None


def validate_customer_update_form(form_data):
    errors = []
    payload = {}

    name = (form_data.get("name") or "").strip()
    phone = (form_data.get("phone") or "").strip()

    if not name:
        errors.append(_("Customer name is required"))

    if not is_valid_phone(phone):
        errors.append(_("Phone must be 10 to 15 digits (optional + prefix)"))

    payload.update({"name": name, "phone": phone})
    return payload, errors
