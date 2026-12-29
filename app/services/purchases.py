from decimal import Decimal, InvalidOperation

from app import db
from app.models.purchase import Purchase
from app.models.purchase_item import PurchaseItem
from app.models.product import Product
from app.models.supplier import Supplier
from app.services.inventory import increase_stock


def create_purchase(
    invoice_number,
    supplier_id,
    items,
    discount_amount=0,
    tax_amount=0,
    notes=None,
    created_by_id=None
):
    if not invoice_number or not invoice_number.strip():
        raise ValueError("Invoice number is required.")

    if not items:
        raise ValueError("At least one purchase item is required.")

    supplier = db.session.get(Supplier, supplier_id)

    if supplier is None or not supplier.is_active:
        raise ValueError("Valid active supplier is required.")

    if Purchase.query.filter_by(invoice_number=invoice_number).first():
        raise ValueError("Invoice number already exists.")

    try:
        discount = Decimal(str(discount_amount))
        tax = Decimal(str(tax_amount))

        if not discount.is_finite() or not tax.is_finite():
            raise ValueError("Invalid discount or tax.")

        if discount < 0 or tax < 0:
            raise ValueError("Discount and tax cannot be negative.")

        purchase = Purchase(
            invoice_number=invoice_number.strip(),
            supplier_id=supplier.id,
            discount_amount=discount,
            tax_amount=tax,
            notes=notes,
            created_by_id=created_by_id
        )

        subtotal = Decimal("0.00")

        for item in items:
            product_id = int(item["product_id"])
            quantity = int(item["quantity"])
            unit_cost = Decimal(str(item["unit_cost"]))

            product = db.session.get(Product, product_id)

            if product is None or not product.is_active:
                raise ValueError("Invalid or inactive product.")

            if quantity <= 0:
                raise ValueError("Quantity must be greater than zero.")

            if not unit_cost.is_finite() or unit_cost < 0:
                raise ValueError("Invalid unit cost.")

            line_total = Decimal(quantity) * unit_cost
            subtotal += line_total

            purchase_item = PurchaseItem(
                product=product,
                quantity=quantity,
                unit_cost=unit_cost,
                line_total=line_total
            )

            purchase.items.append(purchase_item)

        if discount > subtotal:
            raise ValueError("Discount cannot exceed subtotal.")

        purchase.subtotal = subtotal
        purchase.total_amount = subtotal - discount + tax

        db.session.add(purchase)
        db.session.commit()

        return purchase

    except (ValueError, InvalidOperation, TypeError, KeyError):
        db.session.rollback()
        raise

    except Exception:
        db.session.rollback()
        raise


def complete_purchase(purchase_id):
    try:
        purchase = db.session.execute(
            db.select(Purchase)
            .where(Purchase.id == purchase_id)
            .with_for_update()
        ).scalar_one_or_none()

        if purchase is None:
            raise ValueError("Purchase not found.")

        if purchase.status != "draft":
            raise ValueError("Only draft purchases can be completed.")

        if not purchase.items:
            raise ValueError("Purchase has no items.")

        for item in purchase.items:
            increase_stock(item.product_id, item.quantity)

        purchase.status = "completed"
        db.session.commit()

        return purchase

    except Exception:
        db.session.rollback()
        raise
