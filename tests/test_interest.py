import pytest

from services.interest_service import (
    calculate_cycle_due,
    calculate_flat_interest,
    calculate_reducing_interest,
)


def test_calculate_flat_interest():
    assert calculate_flat_interest(1000, 5) == 50.0


def test_calculate_reducing_interest():
    assert calculate_reducing_interest(800, 10) == 80.0


def test_calculate_cycle_due():
    assert calculate_cycle_due(250, 25) == 275.0


def test_interest_negative_values_raise():
    with pytest.raises(ValueError):
        calculate_flat_interest(-10, 2)

    with pytest.raises(ValueError):
        calculate_reducing_interest(-10, 2)
