from decimal import Decimal, InvalidOperation

from app import db
from app.models.customer import Customer


def create_customer(
    full_name,
    phone=None,
    email=None,
    address=None,
    city=None,
    opening_balance=0
):
    try:
        if not isinstance(full_name, str) or not full_name.strip():
            raise ValueError("Customer name is required.")

        balance = Decimal(str(opening_balance))

        if not balance.is_finite():
            raise ValueError("Invalid opening balance.")

        customer = Customer(
            full_name=full_name.strip(),
            phone=phone.strip() if phone else None,
            email=email.strip() if email else None,
            address=address.strip() if address else None,
            city=city.strip() if city else None,
            opening_balance=balance
        )

        db.session.add(customer)
        db.session.commit()

        return customer

    except (ValueError, InvalidOperation, TypeError):
        db.session.rollback()
        raise
    except Exception:
        db.session.rollback()
        raise


def update_customer(customer_id, **data):
    try:
        customer = db.session.get(Customer, customer_id)

        if customer is None:
            raise ValueError("Customer not found.")

        if "full_name" in data:
            if not isinstance(data["full_name"], str) or not data["full_name"].strip():
                raise ValueError("Customer name is required.")
            customer.full_name = data["full_name"].strip()

        for field in ("phone", "email", "address", "city"):
            if field in data:
                value = data[field]
                setattr(customer, field, value.strip() if value else None)

        if "opening_balance" in data:
            balance = Decimal(str(data["opening_balance"]))
            if not balance.is_finite():
                raise ValueError("Invalid opening balance.")
            customer.opening_balance = balance

        db.session.commit()
        return customer

    except (ValueError, InvalidOperation, TypeError):
        db.session.rollback()
        raise
    except Exception:
        db.session.rollback()
        raise


def deactivate_customer(customer_id):
    customer = db.session.get(Customer, customer_id)

    if customer is None:
        raise ValueError("Customer not found.")

    customer.is_active = False
    db.session.commit()
    return customer


def reactivate_customer(customer_id):
    customer = db.session.get(Customer, customer_id)

    if customer is None:
        raise ValueError("Customer not found.")

    customer.is_active = True
    db.session.commit()
    return customer


def get_customer(customer_id):
    return db.session.get(Customer, customer_id)
