from datetime import date
from decimal import InvalidOperation

from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import current_user
from sqlalchemy import func, or_, and_

from app import db
from app.models.payment import Payment
from app.models.sale import Sale
from app.models.purchase import Purchase
from app.models.customer import Customer
from app.models.supplier import Supplier
from app.models.user import User
from app.services.payments import (
    record_customer_payment,
    record_supplier_payment
)


payments_bp = Blueprint("payments", __name__, url_prefix="/payments")


@payments_bp.route("/")
def index():

    # Filter values
    payment_type = request.args.get("type", "").strip()
    supplier_id = request.args.get("supplier_id", "").strip()
    status = request.args.get("status", "").strip()
    employee_id = request.args.get("employee_id", "").strip()
    search = request.args.get("search", "").strip()
    date_from = request.args.get("date_from", "").strip()
    date_to = request.args.get("date_to", "").strip()

    # Supplier dropdown
    suppliers = Supplier.query.order_by(Supplier.company_name).all()
    employees = User.query.order_by(User.full_name).all()

    # Supplier-wise outstanding summary
    purchase_query = Purchase.query.filter_by(status="completed")

    if supplier_id.isdigit():
        purchase_query = purchase_query.filter(
            Purchase.supplier_id == int(supplier_id)
        )

    completed_purchases = purchase_query.order_by(
        Purchase.purchase_date.desc()
    ).all()

    purchase_ids = [p.id for p in completed_purchases]

    payment_totals = {}

    if purchase_ids:
        rows = db.session.query(
            Payment.purchase_id,
            func.coalesce(func.sum(Payment.amount), 0)
        ).filter(
            Payment.payment_type == "supplier",
            Payment.purchase_id.in_(purchase_ids)
        ).group_by(
            Payment.purchase_id
        ).all()

        payment_totals = {
            purchase_id: float(amount or 0)
            for purchase_id, amount in rows
        }

    supplier_summary = {}

    for purchase in completed_purchases:
        sid = purchase.supplier_id

        if sid not in supplier_summary:
            supplier_summary[sid] = {
                "supplier": purchase.supplier,
                "purchase_total": 0.0,
                "paid_total": 0.0,
                "due_total": 0.0,
                "invoice_count": 0
            }

        paid = payment_totals.get(purchase.id, 0.0)
        total = float(purchase.total_amount or 0)

        supplier_summary[sid]["purchase_total"] += total
        supplier_summary[sid]["paid_total"] += paid
        supplier_summary[sid]["due_total"] += max(0.0, total - paid)
        supplier_summary[sid]["invoice_count"] += 1

    summary_rows = list(supplier_summary.values())

    for row in summary_rows:
        if row["due_total"] <= 0:
            row["status"] = "paid"
        elif row["paid_total"] > 0:
            row["status"] = "partial"
        else:
            row["status"] = "unpaid"

    if status in ("paid", "partial", "unpaid"):
        summary_rows = [
            row for row in summary_rows
            if row["status"] == status
        ]

    total_purchase_amount = sum(
        row["purchase_total"] for row in supplier_summary.values()
    )
    total_paid_amount = sum(
        row["paid_total"] for row in supplier_summary.values()
    )
    total_due_amount = sum(
        row["due_total"] for row in supplier_summary.values()
    )
    suppliers_with_balance = sum(
        1 for row in supplier_summary.values()
        if row["due_total"] > 0
    )

    # Payment history query
    payment_query = Payment.query.outerjoin(
        Payment.sale
    ).outerjoin(
        Payment.purchase
    ).outerjoin(
        Purchase.supplier
    ).outerjoin(
        Sale.customer
    )

    if employee_id.isdigit():
        payment_query = payment_query.filter(
            Payment.created_by_id == int(employee_id)
        )

    if payment_type in ("customer", "supplier"):
        payment_query = payment_query.filter(
            Payment.payment_type == payment_type
        )

    if supplier_id.isdigit():
        payment_query = payment_query.filter(
            Purchase.supplier_id == int(supplier_id)
        )

    if date_from:
        try:
            payment_query = payment_query.filter(
                Payment.payment_date >= date.fromisoformat(date_from)
            )
        except ValueError:
            date_from = ""

    if date_to:
        try:
            payment_query = payment_query.filter(
                Payment.payment_date <= date.fromisoformat(date_to)
            )
        except ValueError:
            date_to = ""

    if search:
        term = f"%{search}%"
        payment_query = payment_query.filter(or_(
            Payment.reference_number.ilike(term),
            Sale.invoice_number.ilike(term),
            Purchase.invoice_number.ilike(term),
            Supplier.company_name.ilike(term),
            Customer.full_name.ilike(term)
        ))

    if status in ("paid", "partial", "unpaid"):
        payment_query = payment_query.filter(or_(
            and_(
                Payment.payment_type == "supplier",
                Purchase.payment_status == status
            ),
            and_(
                Payment.payment_type == "customer",
                Sale.payment_status == status
            )
        ))

    payments = payment_query.order_by(
        Payment.payment_date.desc(),
        Payment.id.desc()
    ).all()

    return render_template(
        "payments/index.html",
        payments=payments,
        suppliers=suppliers,
        employees=employees,
        supplier_summary=summary_rows,
        total_purchase_amount=total_purchase_amount,
        total_paid_amount=total_paid_amount,
        total_due_amount=total_due_amount,
        suppliers_with_balance=suppliers_with_balance,
        filters={
            "type": payment_type,
            "supplier_id": supplier_id,
            "status": status,
            "employee_id": employee_id,
            "search": search,
            "date_from": date_from,
            "date_to": date_to
        }
    )


@payments_bp.route("/customer/add", methods=["GET", "POST"])
def customer_add():
    status_filter = request.args.get("status", "").strip().lower()

    all_invoices = Sale.query.filter_by(
        status="completed"
    ).order_by(Sale.id.desc()).all()

    invoice_ids = [invoice.id for invoice in all_invoices]
    payment_totals = {}

    if invoice_ids:
        rows = db.session.query(
            Payment.sale_id,
            func.coalesce(func.sum(Payment.amount), 0)
        ).filter(
            Payment.payment_type == "customer",
            Payment.sale_id.in_(invoice_ids)
        ).group_by(Payment.sale_id).all()

        payment_totals = {
            sale_id: float(amount or 0)
            for sale_id, amount in rows
        }

    invoice_rows = []

    for invoice in all_invoices:
        total = float(invoice.total_amount or 0)
        received = payment_totals.get(invoice.id, 0.0)
        remaining = max(0.0, total - received)

        if remaining <= 0.005:
            invoice_status = "paid"
        elif received > 0.005:
            invoice_status = "partial"
        else:
            invoice_status = "unpaid"

        invoice_rows.append({
            "invoice": invoice,
            "total": total,
            "received": received,
            "remaining": remaining,
            "status": invoice_status
        })

    if status_filter in ("paid", "partial", "unpaid"):
        displayed_rows = [
            row for row in invoice_rows
            if row["status"] == status_filter
        ]
    else:
        displayed_rows = invoice_rows

    if request.method == "POST":
        try:
            sale_id = int(request.form.get("sale_id", ""))
            payment_date = date.fromisoformat(
                request.form.get("payment_date", "")
            )

            record_customer_payment(
                sale_id=sale_id,
                amount=request.form.get("amount"),
                payment_date=payment_date,
                payment_method=request.form.get("payment_method", "cash"),
                reference_number=request.form.get("reference_number", "").strip() or None,
                notes=request.form.get("notes", "").strip() or None,
                created_by_id=current_user.id
            )

            flash("Customer payment recorded successfully.", "success")
            return redirect(url_for("payments.customer_add"))

        except (ValueError, InvalidOperation, TypeError) as error:
            flash(str(error), "danger")

    return render_template(
        "payments/customer_form.html",
        invoice_rows=displayed_rows,
        all_invoice_rows=invoice_rows,
        status_filter=status_filter,
        today=date.today().isoformat()
    )


@payments_bp.route("/supplier/add", methods=["GET", "POST"])
def supplier_add():
    invoices = Purchase.query.filter_by(
        status="completed"
    ).order_by(Purchase.id.desc()).all()

    if request.method == "POST":
        try:
            purchase_id = int(request.form.get("purchase_id", ""))
            payment_date = date.fromisoformat(
                request.form.get("payment_date", "")
            )

            record_supplier_payment(
                purchase_id=purchase_id,
                amount=request.form.get("amount"),
                payment_date=payment_date,
                payment_method=request.form.get("payment_method", "cash"),
                reference_number=request.form.get("reference_number", "").strip() or None,
                notes=request.form.get("notes", "").strip() or None,
            created_by_id=current_user.id
            )

            flash("Supplier payment recorded successfully.", "success")
            return redirect(url_for("payments.index"))

        except (ValueError, InvalidOperation, TypeError) as error:
            flash(str(error), "danger")

    return render_template(
        "payments/supplier_form.html",
        invoices=invoices,
        today=date.today().isoformat()
    )
