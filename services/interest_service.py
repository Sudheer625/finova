from decimal import Decimal, ROUND_HALF_UP


def _to_money(value):
    return float(Decimal(value).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def calculate_flat_interest(principal, rate):
    if principal < 0 or rate < 0:
        raise ValueError("Principal and rate must be non-negative")
    return _to_money(principal * (rate / 100.0))


def calculate_reducing_interest(balance, rate):
    if balance < 0 or rate < 0:
        raise ValueError("Balance and rate must be non-negative")
    return _to_money(balance * (rate / 100.0))


def calculate_cycle_due(principal_component, interest_component):
    return _to_money(principal_component + interest_component)
