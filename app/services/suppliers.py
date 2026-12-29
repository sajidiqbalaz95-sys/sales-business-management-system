from decimal import Decimal

from app import db
from app.models.supplier import Supplier


def create_supplier(
    company_name,
    contact_person=None,
    phone=None,
    email=None,
    address=None,
    city=None,
    opening_balance=0
):
    company_name = (company_name or "").strip()

    if not company_name:
        raise ValueError("Company name is required.")

    try:
        balance = Decimal(str(opening_balance))

        if not balance.is_finite():
            raise ValueError("Invalid opening balance.")

        if balance < 0:
            raise ValueError("Opening balance cannot be negative.")

        supplier = Supplier(
            company_name=company_name,
            contact_person=(contact_person or "").strip() or None,
            phone=(phone or "").strip() or None,
            email=(email or "").strip() or None,
            address=(address or "").strip() or None,
            city=(city or "").strip() or None,
            opening_balance=balance
        )

        db.session.add(supplier)
        db.session.commit()

        return supplier

    except Exception:
        db.session.rollback()
        raise


def update_supplier(supplier_id, **data):
    supplier = db.session.get(Supplier, supplier_id)

    if supplier is None:
        raise ValueError("Supplier not found.")

    if "company_name" in data:
        company_name = (data["company_name"] or "").strip()

        if not company_name:
            raise ValueError("Company name is required.")

        supplier.company_name = company_name

    for field in [
        "contact_person",
        "phone",
        "email",
        "address",
        "city"
    ]:
        if field in data:
            supplier_value = (data[field] or "").strip()
            setattr(supplier, field, supplier_value or None)

    if "opening_balance" in data:
        balance = Decimal(str(data["opening_balance"]))

        if not balance.is_finite() or balance < 0:
            raise ValueError("Invalid opening balance.")

        supplier.opening_balance = balance

    try:
        db.session.commit()
        return supplier

    except Exception:
        db.session.rollback()
        raise


def deactivate_supplier(supplier_id):
    supplier = db.session.get(Supplier, supplier_id)

    if supplier is None:
        raise ValueError("Supplier not found.")

    supplier.is_active = False
    db.session.commit()

    return supplier


def activate_supplier(supplier_id):
    supplier = db.session.get(Supplier, supplier_id)

    if supplier is None:
        raise ValueError("Supplier not found.")

    supplier.is_active = True
    db.session.commit()

    return supplier


def get_active_suppliers():
    return Supplier.query.filter_by(
        is_active=True
    ).order_by(Supplier.company_name.asc()).all()


def get_all_suppliers():
    return Supplier.query.order_by(
        Supplier.id.desc()
    ).all()
