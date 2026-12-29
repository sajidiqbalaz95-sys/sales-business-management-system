from datetime import date
from decimal import Decimal, InvalidOperation

from sqlalchemy import func, select

from app import db
from app.models.payment import Payment
from app.models.sale import Sale
from app.models.purchase import Purchase


def _record_payment(
    invoice_model,
    invoice_id,
    payment_type,
    amount,
    payment_date=None,
    payment_method="cash",
    reference_number=None,
    notes=None,
    created_by_id=None,
):
    try:
        amount = Decimal(str(amount))
    except (InvalidOperation, TypeError, ValueError):
        raise ValueError("Invalid payment amount.")

    if not amount.is_finite() or amount <= 0:
        raise ValueError("Payment amount must be greater than zero.")

    if payment_type not in ("customer", "supplier"):
        raise ValueError("Invalid payment type.")

    if payment_date is None:
        payment_date = date.today()

    if not isinstance(payment_date, date):
        raise ValueError("Invalid payment date.")

    if not payment_method or not payment_method.strip():
        raise ValueError("Payment method is required.")

    try:
        invoice = db.session.execute(
            select(invoice_model)
            .where(invoice_model.id == invoice_id)
            .with_for_update()
        ).scalar_one_or_none()

        if invoice is None:
            raise ValueError("Invoice not found.")

        if invoice.status != "completed":
            raise ValueError("Only completed invoices can receive payments.")

        if payment_type == "customer" and invoice_model is not Sale:
            raise ValueError("Invalid customer invoice.")

        if payment_type == "supplier" and invoice_model is not Purchase:
            raise ValueError("Invalid supplier invoice.")

        foreign_key = "sale_id" if payment_type == "customer" else "purchase_id"

        paid_amount = db.session.execute(
            select(func.coalesce(func.sum(Payment.amount), 0))
            .where(getattr(Payment, foreign_key) == invoice.id)
        ).scalar_one()

        paid_amount = Decimal(str(paid_amount or 0))
        total_amount = Decimal(str(invoice.total_amount))
        remaining = total_amount - paid_amount

        if remaining <= 0:
            raise ValueError("This invoice is already fully paid.")

        if amount > remaining:
            raise ValueError(
                f"Payment exceeds remaining balance of {remaining:.2f}."
            )

        payment = Payment(
            payment_type=payment_type,
            sale_id=invoice.id if payment_type == "customer" else None,
            purchase_id=invoice.id if payment_type == "supplier" else None,
            amount=amount,
            payment_date=payment_date,
            payment_method=payment_method.strip(),
            reference_number=reference_number,
            notes=notes,
            created_by_id=created_by_id,
        )

        db.session.add(payment)

        new_paid_amount = paid_amount + amount

        if new_paid_amount >= total_amount:
            invoice.payment_status = "paid"
        elif new_paid_amount > 0:
            invoice.payment_status = "partial"
        else:
            invoice.payment_status = "unpaid"

        db.session.commit()
        return payment

    except Exception:
        db.session.rollback()
        raise


def record_customer_payment(sale_id, amount, **kwargs):
    return _record_payment(
        Sale, sale_id, "customer", amount, **kwargs
    )


def record_supplier_payment(purchase_id, amount, **kwargs):
    return _record_payment(
        Purchase, purchase_id, "supplier", amount, **kwargs
    )
