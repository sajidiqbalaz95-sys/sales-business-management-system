from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import current_user
from decimal import InvalidOperation

from app.models.expense import Expense
from app.models.user import User
from app.services.expenses import (
    create_expense,
    update_expense,
    get_expense,
    delete_expense
)

expenses_bp = Blueprint("expenses", __name__, url_prefix="/expenses")


@expenses_bp.route("/")
def index():
    expenses = Expense.query.order_by(
        Expense.expense_date.desc(),
        Expense.id.desc()
    ).all()

    employees = User.query.filter_by(
        is_active=True
    ).order_by(User.full_name.asc()).all()

    return render_template(
        "expenses/index.html",
        expenses=expenses,
        employees=employees
    )


@expenses_bp.route("/add", methods=["GET", "POST"])
def add():
    if request.method == "POST":
        try:
            create_expense(
                title=request.form.get("title"),
                category=request.form.get("category"),
                amount=request.form.get("amount"),
                expense_date=request.form.get("expense_date") or None,
                payment_method=request.form.get("payment_method"),
                description=request.form.get("description"),
                created_by_id=current_user.id
            )
            flash("Expense added successfully.", "success")
            return redirect(url_for("expenses.index"))

        except (ValueError, TypeError, InvalidOperation) as error:
            flash(str(error), "danger")

    return render_template("expenses/form.html", expense=None)


@expenses_bp.route("/edit/<int:expense_id>", methods=["GET", "POST"])
def edit(expense_id):
    expense = get_expense(expense_id)

    if expense is None:
        flash("Expense not found.", "danger")
        return redirect(url_for("expenses.index"))

    if request.method == "POST":
        try:
            update_expense(
                expense_id,
                title=request.form.get("title"),
                category=request.form.get("category"),
                amount=request.form.get("amount"),
                expense_date=request.form.get("expense_date"),
                payment_method=request.form.get("payment_method"),
                description=request.form.get("description")
            )
            flash("Expense updated successfully.", "success")
            return redirect(url_for("expenses.index"))

        except (ValueError, TypeError, InvalidOperation) as error:
            flash(str(error), "danger")

    return render_template("expenses/form.html", expense=expense)


@expenses_bp.route("/delete/<int:expense_id>", methods=["POST"])
def delete(expense_id):
    try:
        delete_expense(expense_id)
        flash("Expense deleted successfully.", "success")
    except ValueError as error:
        flash(str(error), "danger")

    return redirect(url_for("expenses.index"))
