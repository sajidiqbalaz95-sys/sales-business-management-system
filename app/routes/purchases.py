from flask import Blueprint, render_template, request, redirect, url_for, flash, abort
from flask_login import current_user
from decimal import InvalidOperation

from app.services.purchases import (
    create_purchase,
    complete_purchase
)
from app.models.purchase import Purchase
from app.models.supplier import Supplier
from app.models.product import Product
from app.models.user import User


purchases_bp = Blueprint(
    "purchases",
    __name__,
    url_prefix="/purchases"
)


@purchases_bp.route("/")
def index():
    query = Purchase.query.outerjoin(Purchase.created_by)

    employees = []
    employee_id = ""

    # Inventory staff can only see their own purchases.
    if current_user.role == "inventory_staff":
        query = query.filter(
            Purchase.created_by_id == current_user.id
        )

    # Admin and manager can filter by employee.
    elif current_user.role in ("admin", "manager"):
        employees = User.query.filter_by(
            is_active=True
        ).order_by(User.full_name.asc()).all()

        employee_id = request.args.get("employee_id", "").strip()

        if employee_id.isdigit():
            query = query.filter(
                Purchase.created_by_id == int(employee_id)
            )
        else:
            employee_id = ""

    purchases = query.order_by(
        Purchase.id.desc()
    ).all()

    return render_template(
        "purchases/index.html",
        purchases=purchases,
        employees=employees,
        employee_id=employee_id
    )


@purchases_bp.route("/add", methods=["GET", "POST"])
def add():
    suppliers = Supplier.query.filter_by(
        is_active=True
    ).order_by(Supplier.company_name.asc()).all()

    products = Product.query.filter_by(
        is_active=True
    ).order_by(Product.name.asc()).all()

    if request.method == "POST":
        try:
            product_ids = request.form.getlist("product_id[]")
            quantities = request.form.getlist("quantity[]")
            unit_costs = request.form.getlist("unit_cost[]")

            if not (
                len(product_ids) == len(quantities) == len(unit_costs)
            ):
                raise ValueError("Invalid purchase items.")

            items = []

            for product_id, quantity, unit_cost in zip(
                product_ids, quantities, unit_costs
            ):
                if not product_id:
                    continue

                items.append({
                    "product_id": product_id,
                    "quantity": quantity,
                    "unit_cost": unit_cost
                })

            purchase = create_purchase(
                invoice_number=request.form.get("invoice_number", "").strip(),
                supplier_id=int(request.form.get("supplier_id", "")),
                items=items,
                discount_amount=request.form.get("discount_amount", "0"),
                tax_amount=request.form.get("tax_amount", "0"),
                notes=request.form.get("notes", "").strip() or None,
                created_by_id=current_user.id
            )

            flash("Purchase created successfully as draft.", "success")
            return redirect(url_for("purchases.index"))

        except (ValueError, InvalidOperation, TypeError) as error:
            flash(str(error), "danger")

    return render_template(
        "purchases/form.html",
        suppliers=suppliers,
        products=products
    )


@purchases_bp.route("/complete/<int:purchase_id>", methods=["POST"])
def complete(purchase_id):
    purchase = Purchase.query.get_or_404(purchase_id)

    if (
        current_user.role not in ("admin", "manager")
        and purchase.created_by_id != current_user.id
    ):
        abort(403)

    try:
        complete_purchase(purchase_id)
        flash("Purchase completed and stock updated successfully.", "success")

    except ValueError as error:
        flash(str(error), "danger")

    return redirect(url_for("purchases.index"))
