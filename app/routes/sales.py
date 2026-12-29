from datetime import date
from decimal import InvalidOperation

from flask import Blueprint, render_template, request, redirect, url_for, flash, abort
from flask_login import current_user
from sqlalchemy import or_

from app.services.sales import create_sale, complete_sale
from app.models.sale import Sale
from app.models.customer import Customer
from app.models.product import Product
from app.models.user import User


sales_bp = Blueprint(
    "sales",
    __name__,
    url_prefix="/sales"
)


@sales_bp.route("/")
def index():
    search = request.args.get("q", "").strip()
    payment_status = request.args.get("payment_status", "all").strip().lower()
    sale_status = request.args.get("sale_status", "all").strip().lower()
    from_date = request.args.get("from_date", "").strip()
    to_date = request.args.get("to_date", "").strip()

    query = Sale.query.outerjoin(
        Sale.customer
    ).outerjoin(Sale.created_by)

    employees = []
    employee_id = ""

    # Staff members can only see their own sales.
    if current_user.role == "sales_staff":
        query = query.filter(
            Sale.created_by_id == current_user.id
        )

    # Admin and manager can filter by employee.
    elif current_user.role in ("admin", "manager"):
        employees = User.query.filter_by(
            is_active=True
        ).order_by(User.full_name.asc()).all()

        employee_id = request.args.get("employee_id", "").strip()

        if employee_id.isdigit():
            query = query.filter(
                Sale.created_by_id == int(employee_id)
            )
        else:
            employee_id = ""

    # Search invoice number, customer or employee name
    if search:
        search_term = f"%{search}%"
        query = query.filter(
            or_(
                Sale.invoice_number.ilike(search_term),
                Customer.full_name.ilike(search_term),
                User.full_name.ilike(search_term)
            )
        )

    # Payment status
    if payment_status in ("paid", "partial", "unpaid"):
        query = query.filter(
            Sale.payment_status == payment_status
        )

    # Sale status
    if sale_status in ("draft", "completed"):
        query = query.filter(
            Sale.status == sale_status
        )

    # From date
    if from_date:
        try:
            query = query.filter(
                Sale.sale_date >= date.fromisoformat(from_date)
            )
        except ValueError:
            flash("Invalid From Date filter.", "warning")
            from_date = ""

    # To date
    if to_date:
        try:
            query = query.filter(
                Sale.sale_date <= date.fromisoformat(to_date)
            )
        except ValueError:
            flash("Invalid To Date filter.", "warning")
            to_date = ""

    sales = query.order_by(Sale.id.desc()).all()

    return render_template(
        "sales/index.html",
        sales=sales,
        search=search,
        payment_status=payment_status,
        sale_status=sale_status,
        from_date=from_date,
        to_date=to_date,
        employees=employees,
        employee_id=employee_id
    )


@sales_bp.route("/add", methods=["GET", "POST"])
def add():
    customers = Customer.query.filter_by(
        is_active=True
    ).order_by(Customer.full_name.asc()).all()

    products = Product.query.filter_by(
        is_active=True
    ).order_by(Product.name.asc()).all()

    if request.method == "POST":
        try:
            product_ids = request.form.getlist("product_id[]")
            quantities = request.form.getlist("quantity[]")
            unit_prices = request.form.getlist("unit_price[]")

            if not (
                len(product_ids) == len(quantities) == len(unit_prices)
            ):
                raise ValueError("Invalid sale items.")

            items = []

            for product_id, quantity, unit_price in zip(
                product_ids, quantities, unit_prices
            ):
                if not product_id:
                    continue

                items.append({
                    "product_id": product_id,
                    "quantity": quantity,
                    "unit_price": unit_price
                })

            customer_id = request.form.get("customer_id") or None

            create_sale(
                invoice_number=request.form.get("invoice_number", "").strip(),
                customer_id=customer_id,
                items=items,
                discount_amount=request.form.get("discount_amount", "0"),
                tax_amount=request.form.get("tax_amount", "0"),
                notes=request.form.get("notes", "").strip() or None,
                created_by_id=current_user.id
            )

            flash("Sale invoice created successfully as draft.", "success")
            return redirect(url_for("sales.index"))

        except (ValueError, InvalidOperation, TypeError) as error:
            flash(str(error), "danger")

    return render_template(
        "sales/form.html",
        customers=customers,
        products=products
    )


@sales_bp.route("/complete/<int:sale_id>", methods=["POST"])
def complete(sale_id):
    sale = Sale.query.get_or_404(sale_id)

    if (
        current_user.role not in ("admin", "manager")
        and sale.created_by_id != current_user.id
    ):
        abort(403)

    try:
        complete_sale(sale_id)
        flash("Sale completed and stock deducted successfully.", "success")

    except ValueError as error:
        flash(str(error), "danger")

    return redirect(url_for("sales.index"))
