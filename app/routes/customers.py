from flask import Blueprint, render_template, request, redirect, url_for, flash
from sqlalchemy import or_

from app.models.customer import Customer
from app.services.customers import (
    create_customer,
    update_customer,
    deactivate_customer,
    reactivate_customer
)

customers_bp = Blueprint(
    "customers",
    __name__,
    url_prefix="/customers"
)


@customers_bp.route("/")
def index():
    search = request.args.get("q", "").strip()
    status = request.args.get("status", "all").strip().lower()

    query = Customer.query

    if search:
        search_term = f"%{search}%"
        query = query.filter(
            or_(
                Customer.full_name.ilike(search_term),
                Customer.phone.ilike(search_term),
                Customer.email.ilike(search_term),
                Customer.city.ilike(search_term)
            )
        )

    if status == "active":
        query = query.filter_by(is_active=True)
    elif status == "inactive":
        query = query.filter_by(is_active=False)

    customers = query.order_by(Customer.id.desc()).all()

    return render_template(
        "customers/index.html",
        customers=customers,
        search=search,
        status=status
    )


@customers_bp.route("/add", methods=["GET", "POST"])
def add():
    if request.method == "POST":
        try:
            create_customer(
                full_name=request.form.get("full_name", ""),
                phone=request.form.get("phone"),
                email=request.form.get("email"),
                address=request.form.get("address"),
                city=request.form.get("city"),
                opening_balance=request.form.get("opening_balance", "0")
            )

            flash("Customer added successfully.", "success")
            return redirect(url_for("customers.index"))

        except (ValueError, TypeError) as error:
            flash(str(error), "danger")

    return render_template("customers/form.html", customer=None)


@customers_bp.route("/edit/<int:customer_id>", methods=["GET", "POST"])
def edit(customer_id):
    customer = Customer.query.get_or_404(customer_id)

    if request.method == "POST":
        try:
            update_customer(
                customer_id,
                full_name=request.form.get("full_name", ""),
                phone=request.form.get("phone"),
                email=request.form.get("email"),
                address=request.form.get("address"),
                city=request.form.get("city"),
                opening_balance=request.form.get("opening_balance", "0")
            )

            flash("Customer updated successfully.", "success")
            return redirect(url_for("customers.index"))

        except (ValueError, TypeError) as error:
            flash(str(error), "danger")

    return render_template(
        "customers/form.html",
        customer=customer
    )


@customers_bp.route("/deactivate/<int:customer_id>", methods=["POST"])
def deactivate(customer_id):
    try:
        deactivate_customer(customer_id)
        flash("Customer deactivated successfully.", "success")
    except ValueError as error:
        flash(str(error), "danger")

    return redirect(url_for("customers.index"))


@customers_bp.route("/reactivate/<int:customer_id>", methods=["POST"])
def reactivate(customer_id):
    try:
        reactivate_customer(customer_id)
        flash("Customer reactivated successfully.", "success")
    except ValueError as error:
        flash(str(error), "danger")

    return redirect(url_for("customers.index"))
