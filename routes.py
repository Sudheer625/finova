from io import BytesIO
from datetime import date

from flask import (
    Blueprint,
    abort,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    send_file,
    session,
    url_for,
)
from flask_babel import gettext as _

import models
from services.payment_service import record_payment
from services.schedule_generator import generate_payment_schedule
from utils.helpers import validate_customer_form, validate_customer_update_form, validate_payment_amount
from utils.pdf_export import build_ledger_pdf

main_bp = Blueprint("main", __name__)


@main_bp.before_app_request
def sync_overdue_statuses():
    models.update_overdue_statuses(date.today())


@main_bp.route("/set_language/<lang>")
def set_language(lang):
    supported_locales = current_app.config.get("BABEL_SUPPORTED_LOCALES", ["en"])
    if lang not in supported_locales:
        abort(404)

    session["lang"] = lang
    return redirect(request.referrer or url_for("main.dashboard"))


@main_bp.route("/")
def dashboard():
    metrics = models.get_dashboard_metrics()
    return render_template("dashboard.html", metrics=metrics)


@main_bp.route("/customers")
def customers():
    search = (request.args.get("search") or "").strip()
    phone = (request.args.get("phone") or "").strip()
    status_filter = (request.args.get("status") or "all").strip().lower()
    customer_rows = models.list_customers(search=search, phone=phone, status_filter=status_filter)
    return render_template(
        "customers.html",
        customers=customer_rows,
        filters={"search": search, "phone": phone, "status": status_filter},
    )


@main_bp.route("/customers/add", methods=["GET", "POST"])
def add_customer():
    if request.method == "POST":
        payload, errors = validate_customer_form(request.form)

        if errors:
            for error in errors:
                flash(error, "danger")
            return render_template("add_customer.html", form=request.form)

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

        total_due = round(sum(row["due_amount"] for row in schedule_rows), 2)
        models.add_ledger_entry(
            customer_id=customer_id,
            entry_date=date.today().isoformat(),
            given_amount=payload["principal_amount"],
            paid_amount=0,
            balance=total_due,
            remarks=_("Loan disbursed"),
        )

        flash(_("Customer and loan schedule created"), "success")
        return redirect(url_for("main.customer_profile", customer_id=customer_id))

    return render_template("add_customer.html", form={})


@main_bp.route("/customers/<int:customer_id>")
def customer_profile(customer_id):
    customer = models.get_customer(customer_id)
    if not customer:
        abort(404)

    schedule_rows = models.get_customer_schedule(customer_id)
    ledger_rows = models.get_ledger_entries(customer_id)

    total_paid = round(sum(row["paid_amount"] for row in ledger_rows), 2)
    balance = round(models.get_latest_balance(customer_id), 2)

    return render_template(
        "customer_profile.html",
        customer=customer,
        schedule=schedule_rows,
        total_paid=total_paid,
        balance=balance,
    )


@main_bp.route("/customers/<int:customer_id>/edit", methods=["GET", "POST"])
def edit_customer(customer_id):
    customer = models.get_customer(customer_id)
    if not customer:
        abort(404)

    if request.method == "POST":
        payload, errors = validate_customer_update_form(request.form)
        if errors:
            for error in errors:
                flash(error, "danger")
            form_data = {"name": request.form.get("name", ""), "phone": request.form.get("phone", "")}
            return render_template("edit_customer.html", customer=customer, form=form_data)

        models.update_customer_basic(customer_id, payload["name"], payload["phone"])
        flash(_("Customer details updated"), "success")
        return redirect(url_for("main.customer_profile", customer_id=customer_id))

    return render_template(
        "edit_customer.html",
        customer=customer,
        form={"name": customer["name"], "phone": customer["phone"]},
    )


@main_bp.route("/customers/<int:customer_id>/delete", methods=["POST"])
def delete_customer(customer_id):
    customer = models.get_customer(customer_id)
    if not customer:
        abort(404)

    models.delete_customer(customer_id)
    flash(_("Customer deleted successfully"), "success")
    return redirect(url_for("main.customers"))


@main_bp.route("/customers/<int:customer_id>/payment/<int:schedule_id>", methods=["POST"])
def add_payment(customer_id, schedule_id):
    amount, error = validate_payment_amount(request.form.get("payment_amount"))
    remarks = (request.form.get("remarks") or "").strip()

    if error:
        flash(error, "danger")
    else:
        try:
            result = record_payment(
                customer_id=customer_id,
                schedule_id=schedule_id,
                payment_amount=amount,
                payment_date=date.today(),
                remarks=remarks,
            )
            flash(
                _("Payment recorded. Remaining in cycle: %(remaining).2f", remaining=result["remaining"]),
                "success",
            )
        except ValueError as exc:
            flash(str(exc), "danger")

    next_url = request.referrer or url_for("main.customer_profile", customer_id=customer_id)
    return redirect(next_url)


@main_bp.route("/today-collections")
def today_collections():
    rows = models.get_today_collections(date.today())
    return render_template("today_collections.html", collections=rows)


@main_bp.route("/customers/<int:customer_id>/ledger")
def ledger(customer_id):
    customer = models.get_customer(customer_id)
    if not customer:
        abort(404)

    ledger_rows = models.get_ledger_entries(customer_id)
    balance = models.get_latest_balance(customer_id)
    return render_template("ledger.html", customer=customer, ledger=ledger_rows, balance=balance)


@main_bp.route("/customers/<int:customer_id>/ledger/pdf")
def ledger_pdf(customer_id):
    customer = models.get_customer(customer_id)
    if not customer:
        abort(404)

    schedule_rows = models.get_customer_schedule(customer_id)
    ledger_rows = models.get_ledger_entries(customer_id)
    pdf_data = build_ledger_pdf(customer, schedule_rows, ledger_rows)

    return send_file(
        BytesIO(pdf_data),
        as_attachment=True,
        download_name=f"ledger_{customer_id}.pdf",
        mimetype="application/pdf",
    )
