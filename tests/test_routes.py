from datetime import date, timedelta

import models


def _create_customer_via_route(client, start_date):
    return client.post(
        "/customers/add",
        data={
            "name": "Asha",
            "phone": "+919999999999",
            "principal_amount": "2000",
            "interest_rate": "5",
            "loan_type": "weekly",
            "interest_type": "flat",
            "duration": "2",
            "start_date": start_date.isoformat(),
        },
        follow_redirects=True,
    )


def test_dashboard_route(client):
    response = client.get("/")
    assert response.status_code == 200
    assert b"Dashboard" in response.data


def test_add_customer_route_and_database_insert(client, app):
    response = _create_customer_via_route(client, date.today())
    assert response.status_code == 200
    assert b"Customer and loan schedule created" in response.data

    with app.app_context():
        db = models.get_db()
        customer_count = db.execute("SELECT COUNT(*) FROM customers").fetchone()[0]
        schedule_count = db.execute("SELECT COUNT(*) FROM payment_schedule").fetchone()[0]
        assert customer_count == 1
        assert schedule_count == 2


def test_customers_search_and_filter(client):
    _create_customer_via_route(client, date.today())
    response = client.get("/customers?search=Asha")
    assert response.status_code == 200
    assert b"Asha" in response.data


def test_today_collections_route_shows_due_cycle(client):
    _create_customer_via_route(client, date.today() - timedelta(days=7))
    with client.application.app_context():
        db = models.get_db()
        schedule_id = db.execute("SELECT id FROM payment_schedule ORDER BY id LIMIT 1").fetchone()[0]
        db.execute("UPDATE payment_schedule SET due_date = ? WHERE id = ?", (date.today().isoformat(), schedule_id))
        db.commit()

    response = client.get("/today-collections")
    assert response.status_code == 200
    assert b"Asha" in response.data


def test_ledger_pdf_download(client, app):
    _create_customer_via_route(client, date.today())

    with app.app_context():
        customer_id = models.get_db().execute("SELECT id FROM customers LIMIT 1").fetchone()[0]

    response = client.get(f"/customers/{customer_id}/ledger/pdf")
    assert response.status_code == 200
    assert response.mimetype == "application/pdf"


def test_edit_customer_route_updates_basic_details(client, app):
    _create_customer_via_route(client, date.today())
    with app.app_context():
        customer_id = models.get_db().execute("SELECT id FROM customers LIMIT 1").fetchone()[0]

    response = client.post(
        f"/customers/{customer_id}/edit",
        data={"name": "Asha Updated", "phone": "+919888888888"},
        follow_redirects=True,
    )
    assert response.status_code == 200

    with app.app_context():
        customer = models.get_customer(customer_id)
        assert customer["name"] == "Asha Updated"
        assert customer["phone"] == "+919888888888"


def test_delete_customer_route_removes_customer_and_related_rows(client, app):
    _create_customer_via_route(client, date.today())
    with app.app_context():
        db = models.get_db()
        customer_id = db.execute("SELECT id FROM customers LIMIT 1").fetchone()[0]
        assert db.execute("SELECT COUNT(*) FROM payment_schedule").fetchone()[0] == 2
        assert db.execute("SELECT COUNT(*) FROM ledger").fetchone()[0] >= 1

    response = client.post(f"/customers/{customer_id}/delete", follow_redirects=True)
    assert response.status_code == 200

    with app.app_context():
        db = models.get_db()
        assert db.execute("SELECT COUNT(*) FROM customers").fetchone()[0] == 0
        assert db.execute("SELECT COUNT(*) FROM payment_schedule").fetchone()[0] == 0
        assert db.execute("SELECT COUNT(*) FROM ledger").fetchone()[0] == 0
