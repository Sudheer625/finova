# Micro Lending & Interest Tracking System

A production-oriented Flask application for small lenders to track customers, loans, interest schedules, collections, overdue cycles, and customer ledgers with PDF export.

## Stack

- Backend: Python, Flask
- Frontend: HTML5, CSS3, Bootstrap 5, Vanilla JavaScript
- Templates: Jinja2
- Database: SQLite
- PDF: ReportLab
- i18n: Flask-Babel
- Testing: Pytest

## Features

- Dashboard with:
  - Total Money Given
  - Total Money Collected
  - Total Pending Amount
  - Overdue Customers Count
- Add customer and generate weekly/monthly schedule automatically
- Flat and reducing interest support
- Partial payments with carry-forward to next cycle
- Overdue auto-marking for past-due pending cycles
- Today's collections page with direct payment entry
- Customer profile with full payment schedule
- Customer ledger with PDF download
- Search and filters on customers
- Multilingual UI (English default, Telugu optional) with navbar language switcher
- Input validations for phone, principal, interest rate, and payment amount

## Project Structure

```
loan_tracker/
├── app.py
├── config.py
├── models.py
├── routes.py
├── services/
│   ├── interest_service.py
│   ├── payment_service.py
│   └── schedule_generator.py
├── utils/
│   ├── helpers.py
│   └── pdf_export.py
├── templates/
├── static/
├── tests/
├── database.db
├── requirements.txt
└── README.md
```

## Setup

```bash
pip install -r requirements.txt
python app.py
```

Open `http://127.0.0.1:5000`.

## Run Tests

```bash
pytest
```

## Deploy on Vercel

This project is Vercel-ready with:
- `api/index.py` serverless entrypoint
- `vercel.json` routing config
- temp-directory DB fallback on Vercel (`/tmp/database.db`)

### Steps

```bash
npm i -g vercel
vercel login
vercel
```

For production:
- Set `SECRET_KEY` in Vercel Environment Variables.
- Set `DATABASE_PATH` only if you use an external writable path.

Important:
- SQLite on Vercel serverless is ephemeral. Data can reset between cold starts/deploys.
- For persistent production data, switch to a managed database.

## Deploy on Render

This project is Render-ready with:
- `wsgi.py` WSGI entrypoint
- `Procfile` (`web: gunicorn wsgi:app`)
- `render.yaml` service configuration

### Render Dashboard Steps

1. Push this repo to GitHub.
2. In Render, click **New +** -> **Web Service**.
3. Connect the repository and select the `loan_tracker` root.
4. Use:
   - Build Command: `pip install -r requirements.txt`
   - Start Command: `python -m gunicorn wsgi:app`
5. Add environment variable:
   - `SECRET_KEY` = strong random value
6. Deploy.

### Persistent Data Note

- SQLite file storage on Render without a persistent disk is ephemeral.
- For persistence, add a Render Disk and set:
  - `DATABASE_PATH=/var/data/database.db`

## Notes

- Uses parameterized SQL queries to avoid SQL injection.
- SQLite schema is auto-created on app startup.
- `database.db` path can be overridden using `DATABASE_PATH` environment variable.
