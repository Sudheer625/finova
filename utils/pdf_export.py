from io import BytesIO

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def build_ledger_pdf(customer, schedule_rows, ledger_rows):
    # Report is generated fully in-memory to avoid temp files on the server.
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4)
    styles = getSampleStyleSheet()
    story = []

    story.append(Paragraph(f"Customer Ledger: {customer['name']}", styles["Title"]))
    story.append(Spacer(1, 8))
    story.append(Paragraph(f"Phone: {customer['phone']}", styles["Normal"]))
    story.append(Paragraph(f"Principal: {customer['principal_amount']:.2f}", styles["Normal"]))
    story.append(
        Paragraph(
            f"Interest: {customer['interest_rate']}% ({customer['interest_type'].title()}) | Loan: {customer['loan_type'].title()}",
            styles["Normal"],
        )
    )
    story.append(Spacer(1, 14))

    schedule_data = [["Cycle", "Due Date", "Due", "Paid", "Remaining", "Status"]]
    for row in schedule_rows:
        schedule_data.append(
            [
                row["cycle_number"],
                row["due_date"],
                f"{row['due_amount']:.2f}",
                f"{row['paid_amount']:.2f}",
                f"{row['remaining_amount']:.2f}",
                row["status"],
            ]
        )

    schedule_table = Table(schedule_data, repeatRows=1)
    schedule_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                ("ALIGN", (2, 1), (4, -1), "RIGHT"),
            ]
        )
    )
    story.append(Paragraph("Payment Schedule", styles["Heading3"]))
    story.append(schedule_table)
    story.append(Spacer(1, 14))

    ledger_data = [["Date", "Given", "Paid", "Balance", "Remarks"]]
    for row in ledger_rows:
        ledger_data.append(
            [
                row["date"],
                f"{row['given_amount']:.2f}",
                f"{row['paid_amount']:.2f}",
                f"{row['balance']:.2f}",
                row["remarks"] or "",
            ]
        )

    ledger_table = Table(ledger_data, repeatRows=1)
    ledger_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                ("ALIGN", (1, 1), (3, -1), "RIGHT"),
            ]
        )
    )
    story.append(Paragraph("Ledger", styles["Heading3"]))
    story.append(ledger_table)

    doc.build(story)
    buffer.seek(0)
    return buffer.getvalue()
