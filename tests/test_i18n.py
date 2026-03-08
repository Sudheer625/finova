from datetime import date

import models


def _create_customer(client):
    return client.post(
        "/customers/add",
        data={
            "name": "Meena",
            "phone": "+919811111111",
            "principal_amount": "1500",
            "interest_rate": "5",
            "loan_type": "weekly",
            "interest_type": "flat",
            "duration": "2",
            "start_date": date.today().isoformat(),
        },
        follow_redirects=True,
    )


def test_default_language_is_english(client):
    response = client.get("/")
    assert response.status_code == 200
    assert b"Dashboard" in response.data
    assert b"Add Customer" in response.data


def test_browser_language_telugu_when_session_not_set(client):
    response = client.get("/", headers={"Accept-Language": "te"})
    assert response.status_code == 200
    assert "డ్యాష్‌బోర్డ్".encode("utf-8") in response.data


def test_set_language_route_stores_session(client):
    response = client.get("/set_language/te", follow_redirects=False)
    assert response.status_code == 302

    with client.session_transaction() as sess:
        assert sess["lang"] == "te"


def test_set_language_invalid_code_returns_404(client):
    response = client.get("/set_language/fr")
    assert response.status_code == 404


def test_dashboard_loads_in_telugu_after_language_switch(client):
    client.get("/set_language/te")
    response = client.get("/")
    assert response.status_code == 200
    assert "కస్టమర్ జోడించండి".encode("utf-8") in response.data


def test_main_pages_return_200_in_both_languages(client, app):
    _create_customer(client)
    with app.app_context():
        customer_id = models.get_db().execute("SELECT id FROM customers LIMIT 1").fetchone()[0]

    pages = [
        "/",
        "/customers",
        "/customers/add",
        "/today-collections",
        f"/customers/{customer_id}",
        f"/customers/{customer_id}/ledger",
    ]

    for lang in ("en", "te"):
        client.get(f"/set_language/{lang}")
        for page in pages:
            response = client.get(page)
            assert response.status_code == 200
