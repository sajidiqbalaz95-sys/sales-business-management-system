from flask import Blueprint, render_template, request, redirect, url_for, flash
from decimal import Decimal, InvalidOperation

from app.services.suppliers import (
    create_supplier,
    update_supplier,
    deactivate_supplier,
    activate_supplier,
    get_all_suppliers
)

suppliers_bp = Blueprint(
    "suppliers",
    __name__,
    url_prefix="/suppliers"
)


@suppliers_bp.route("/")
def index():
    suppliers = get_all_suppliers()

    return render_template(
        "suppliers/index.html",
        suppliers=suppliers
    )


@suppliers_bp.route("/add", methods=["GET", "POST"])
def add():
    if request.method == "POST":
        try:
            create_supplier(
                company_name=request.form.get("company_name"),
                contact_person=request.form.get("contact_person"),
                phone=request.form.get("phone"),
                email=request.form.get("email"),
                address=request.form.get("address"),
                city=request.form.get("city"),
                opening_balance=request.form.get("opening_balance", "0")
            )

            flash("Supplier added successfully.", "success")
            return redirect(url_for("suppliers.index"))

        except (ValueError, InvalidOperation, TypeError):
            flash("Please check supplier details.", "danger")

    return render_template("suppliers/form.html")


@suppliers_bp.route("/edit/<int:supplier_id>", methods=["GET", "POST"])
def edit(supplier_id):
    from app.models.supplier import Supplier

    supplier = __import__(
        "app"
    ).db.get_or_404(Supplier, supplier_id)

    if request.method == "POST":
        try:
            update_supplier(
                supplier_id,
                company_name=request.form.get("company_name"),
                contact_person=request.form.get("contact_person"),
                phone=request.form.get("phone"),
                email=request.form.get("email"),
                address=request.form.get("address"),
                city=request.form.get("city"),
                opening_balance=request.form.get("opening_balance", "0")
            )

            flash("Supplier updated successfully.", "success")
            return redirect(url_for("suppliers.index"))

        except (ValueError, InvalidOperation, TypeError):
            flash("Please check supplier details.", "danger")

    return render_template(
        "suppliers/form.html",
        supplier=supplier
    )


@suppliers_bp.route("/deactivate/<int:supplier_id>", methods=["POST"])
def deactivate(supplier_id):
    try:
        deactivate_supplier(supplier_id)
        flash("Supplier deactivated successfully.", "success")
    except ValueError as error:
        flash(str(error), "danger")

    return redirect(url_for("suppliers.index"))


@suppliers_bp.route("/activate/<int:supplier_id>", methods=["POST"])
def activate(supplier_id):
    try:
        activate_supplier(supplier_id)
        flash("Supplier activated successfully.", "success")
    except ValueError as error:
        flash(str(error), "danger")

    return redirect(url_for("suppliers.index"))
