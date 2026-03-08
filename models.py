import sqlite3
from datetime import date, datetime, timezone

from flask import current_app, g

SCHEMA_SQL = """
-- Core domain tables: customer master, installment schedule, and financial ledger.
CREATE TABLE IF NOT EXISTS customers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    phone TEXT NOT NULL,
    principal_amount REAL NOT NULL CHECK(principal_amount > 0),
    interest_rate REAL NOT NULL CHECK(interest_rate >= 0 AND interest_rate <= 100),
    interest_type TEXT NOT NULL CHECK(interest_type IN ('flat', 'reducing')),
    loan_type TEXT NOT NULL CHECK(loan_type IN ('weekly', 'monthly')),
    duration INTEGER NOT NULL CHECK(duration > 0),
    start_date TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS payment_schedule (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_id INTEGER NOT NULL,
    cycle_number INTEGER NOT NULL,
    due_date TEXT NOT NULL,
    due_amount REAL NOT NULL,
    paid_amount REAL NOT NULL DEFAULT 0,
    remaining_amount REAL NOT NULL,
    status TEXT NOT NULL DEFAULT 'pending',
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(customer_id) REFERENCES customers(id) ON DELETE CASCADE,
    UNIQUE(customer_id, cycle_number)
);

CREATE TABLE IF NOT EXISTS ledger (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_id INTEGER NOT NULL,
    date TEXT NOT NULL,
    given_amount REAL NOT NULL DEFAULT 0,
    paid_amount REAL NOT NULL DEFAULT 0,
    balance REAL NOT NULL,
    remarks TEXT,
    FOREIGN KEY(customer_id) REFERENCES customers(id) ON DELETE CASCADE
);
"""


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def close_db(_exception=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    db = get_db()
    db.executescript(SCHEMA_SQL)
    db.commit()


def init_app(app):
    app.teardown_appcontext(close_db)
    with app.app_context():
        init_db()


def create_customer(payload):
    db = get_db()
    cursor = db.execute(
        """
        INSERT INTO customers
        (name, phone, principal_amount, interest_rate, interest_type, loan_type, duration, start_date)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            payload["name"],
            payload["phone"],
            payload["principal_amount"],
            payload["interest_rate"],
            payload["interest_type"],
            payload["loan_type"],
            payload["duration"],
            payload["start_date"],
        ),
    )
    db.commit()
    return cursor.lastrowid


def get_customer(customer_id):
    row = get_db().execute("SELECT * FROM customers WHERE id = ?", (customer_id,)).fetchone()
    return dict(row) if row else None


def update_customer_basic(customer_id, name, phone):
    cursor = get_db().execute(
        """
        UPDATE customers
        SET name = ?, phone = ?
        WHERE id = ?
        """,
        (name, phone, customer_id),
    )
    get_db().commit()
    return cursor.rowcount > 0


def delete_customer(customer_id):
    cursor = get_db().execute("DELETE FROM customers WHERE id = ?", (customer_id,))
    get_db().commit()
    return cursor.rowcount > 0


def list_customers(search="", phone="", status_filter="all"):
    db = get_db()
    rows = db.execute(
        """
        SELECT
            c.*,
            COALESCE(SUM(ps.due_amount), 0) AS scheduled_due,
            COALESCE(SUM(ps.paid_amount), 0) AS scheduled_paid,
            COALESCE(SUM(CASE WHEN ps.status = 'overdue' THEN 1 ELSE 0 END), 0) AS overdue_count,
            COALESCE(SUM(CASE WHEN ps.status IN ('pending', 'overdue') THEN 1 ELSE 0 END), 0) AS open_count
        FROM customers c
        LEFT JOIN payment_schedule ps ON ps.customer_id = c.id
        WHERE c.name LIKE ? AND c.phone LIKE ?
        GROUP BY c.id
        ORDER BY c.created_at DESC
        """,
        (f"%{search}%", f"%{phone}%"),
    ).fetchall()

    customers = []
    for row in rows:
        item = dict(row)
        if item["overdue_count"] > 0:
            item["loan_status"] = "overdue"
        elif item["open_count"] == 0:
            item["loan_status"] = "completed"
        else:
            item["loan_status"] = "pending"

        if status_filter in {"pending", "completed", "overdue"} and item["loan_status"] != status_filter:
            continue
        customers.append(item)

    return customers


def create_payment_schedule(customer_id, schedule_rows):
    db = get_db()
    db.executemany(
        """
        INSERT INTO payment_schedule
        (customer_id, cycle_number, due_date, due_amount, paid_amount, remaining_amount, status, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        [
            (
                customer_id,
                row["cycle_number"],
                row["due_date"],
                row["due_amount"],
                row["paid_amount"],
                row["remaining_amount"],
                row["status"],
                datetime.now(timezone.utc).isoformat(),
            )
            for row in schedule_rows
        ],
    )
    db.commit()


def get_customer_schedule(customer_id):
    rows = get_db().execute(
        "SELECT * FROM payment_schedule WHERE customer_id = ? ORDER BY cycle_number ASC",
        (customer_id,),
    ).fetchall()
    return [dict(row) for row in rows]


def get_schedule(schedule_id, customer_id=None):
    db = get_db()
    if customer_id is None:
        row = db.execute("SELECT * FROM payment_schedule WHERE id = ?", (schedule_id,)).fetchone()
    else:
        row = db.execute(
            "SELECT * FROM payment_schedule WHERE id = ? AND customer_id = ?",
            (schedule_id, customer_id),
        ).fetchone()
    return dict(row) if row else None


def get_next_schedule(customer_id, current_cycle):
    row = get_db().execute(
        """
        SELECT *
        FROM payment_schedule
        WHERE customer_id = ? AND cycle_number > ?
        ORDER BY cycle_number ASC
        LIMIT 1
        """,
        (customer_id, current_cycle),
    ).fetchone()
    return dict(row) if row else None


def update_schedule_payment(schedule_id, paid_amount, remaining_amount, status):
    get_db().execute(
        """
        UPDATE payment_schedule
        SET paid_amount = ?, remaining_amount = ?, status = ?, updated_at = ?
        WHERE id = ?
        """,
        (paid_amount, remaining_amount, status, datetime.now(timezone.utc).isoformat(), schedule_id),
    )
    get_db().commit()


def increment_schedule_due(schedule_id, amount):
    get_db().execute(
        """
        UPDATE payment_schedule
        SET due_amount = due_amount + ?, remaining_amount = remaining_amount + ?, updated_at = ?
        WHERE id = ?
        """,
        (amount, amount, datetime.now(timezone.utc).isoformat(), schedule_id),
    )
    get_db().commit()


def update_overdue_statuses(today_date=None):
    today_text = (today_date or date.today()).isoformat()
    get_db().execute(
        """
        UPDATE payment_schedule
        SET status = 'overdue', updated_at = ?
        WHERE status = 'pending' AND due_date < ? AND remaining_amount > 0
        """,
        (datetime.now(timezone.utc).isoformat(), today_text),
    )
    get_db().commit()


def get_today_collections(today_date=None):
    today_text = (today_date or date.today()).isoformat()
    rows = get_db().execute(
        """
        SELECT ps.*, c.name, c.phone
        FROM payment_schedule ps
        JOIN customers c ON c.id = ps.customer_id
        WHERE ps.due_date = ? AND ps.status IN ('pending', 'overdue')
        ORDER BY c.name ASC
        """,
        (today_text,),
    ).fetchall()
    return [dict(row) for row in rows]


def add_ledger_entry(customer_id, entry_date, given_amount, paid_amount, balance, remarks):
    get_db().execute(
        """
        INSERT INTO ledger (customer_id, date, given_amount, paid_amount, balance, remarks)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (customer_id, entry_date, given_amount, paid_amount, balance, remarks),
    )
    get_db().commit()


def get_ledger_entries(customer_id):
    rows = get_db().execute(
        "SELECT * FROM ledger WHERE customer_id = ? ORDER BY date ASC, id ASC",
        (customer_id,),
    ).fetchall()
    return [dict(row) for row in rows]


def get_latest_balance(customer_id):
    row = get_db().execute(
        "SELECT balance FROM ledger WHERE customer_id = ? ORDER BY date DESC, id DESC LIMIT 1",
        (customer_id,),
    ).fetchone()
    return float(row["balance"]) if row else 0.0


def get_dashboard_metrics():
    db = get_db()
    total_given = db.execute("SELECT COALESCE(SUM(principal_amount), 0) FROM customers").fetchone()[0]
    total_collected = db.execute("SELECT COALESCE(SUM(paid_amount), 0) FROM ledger").fetchone()[0]
    total_pending = db.execute(
        "SELECT COALESCE(SUM(remaining_amount), 0) FROM payment_schedule WHERE status IN ('pending', 'overdue')"
    ).fetchone()[0]
    overdue_count = db.execute(
        "SELECT COUNT(DISTINCT customer_id) FROM payment_schedule WHERE status = 'overdue'"
    ).fetchone()[0]

    return {
        "total_given": round(float(total_given), 2),
        "total_collected": round(float(total_collected), 2),
        "total_pending": round(float(total_pending), 2),
        "overdue_customers": int(overdue_count),
    }
