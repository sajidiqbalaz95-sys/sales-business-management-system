from datetime import date
from decimal import Decimal, InvalidOperation

from app import db
from app.models.expense import Expense


def create_expense(
    title,
    category,
    amount,
    expense_date=None,
    payment_method="Cash",
    description=None,
    created_by_id=None
):
    title = (title or "").strip()
    category = (category or "").strip()
    payment_method = (payment_method or "").strip()

    if not title:
        raise ValueError("Expense title is required.")

    if not category:
        raise ValueError("Expense category is required.")

    if not payment_method:
        raise ValueError("Payment method is required.")

    try:
        amount = Decimal(str(amount))
    except (InvalidOperation, TypeError, ValueError):
        raise ValueError("Invalid expense amount.")

    if not amount.is_finite() or amount <= 0:
        raise ValueError("Expense amount must be greater than zero.")

    if expense_date is None:
        expense_date = date.today()
    elif isinstance(expense_date, str):
        try:
            expense_date = date.fromisoformat(expense_date)
        except ValueError:
            raise ValueError("Invalid expense date.")

    if not isinstance(expense_date, date):
        raise ValueError("Invalid expense date.")

    expense = Expense(
        title=title,
        category=category,
        amount=amount,
        expense_date=expense_date,
        payment_method=payment_method,
        description=description,
        created_by_id=created_by_id
    )

    try:
        db.session.add(expense)
        db.session.commit()
        return expense
    except Exception:
        db.session.rollback()
        raise


def get_expense(expense_id):
    return db.session.get(Expense, expense_id)


def update_expense(expense_id, **data):
    expense = get_expense(expense_id)

    if expense is None:
        raise ValueError("Expense not found.")

    allowed_fields = {
        "title",
        "category",
        "amount",
        "expense_date",
        "payment_method",
        "description"
    }

    for field, value in data.items():
        if field not in allowed_fields:
            raise ValueError(f"Invalid field: {field}")

        if field == "amount":
            try:
                value = Decimal(str(value))
            except (InvalidOperation, TypeError, ValueError):
                raise ValueError("Invalid expense amount.")

            if not value.is_finite() or value <= 0:
                raise ValueError("Expense amount must be greater than zero.")

        if field in {"title", "category", "payment_method"}:
            value = (value or "").strip()
            if not value:
                raise ValueError(f"{field} is required.")

        if field == "expense_date" and isinstance(value, str):
            try:
                value = date.fromisoformat(value)
            except ValueError:
                raise ValueError("Invalid expense date.")

        setattr(expense, field, value)

    try:
        db.session.commit()
        return expense
    except Exception:
        db.session.rollback()
        raise


def delete_expense(expense_id):
    expense = get_expense(expense_id)

    if expense is None:
        raise ValueError("Expense not found.")

    try:
        db.session.delete(expense)
        db.session.commit()
        return True
    except Exception:
        db.session.rollback()
        raise
