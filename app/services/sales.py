from decimal import Decimal, InvalidOperation

from app import db
from app.models.sale import Sale
from app.models.sale_item import SaleItem
from app.models.product import Product
from app.models.customer import Customer


def create_sale(
    invoice_number,
    items,
    customer_id=None,
    discount_amount=0,
    tax_amount=0,
    notes=None,
    created_by_id=None
):
    if not isinstance(invoice_number, str) or not invoice_number.strip():
        raise ValueError("Invoice number is required.")

    if not items:
        raise ValueError("At least one sale item is required.")

    try:
        if customer_id not in (None, ""):
            customer = db.session.get(Customer, int(customer_id))
            if customer is None or not customer.is_active:
                raise ValueError("Valid active customer is required.")
        else:
            customer = None

        if Sale.query.filter_by(invoice_number=invoice_number.strip()).first():
            raise ValueError("Invoice number already exists.")

        discount = Decimal(str(discount_amount))
        tax = Decimal(str(tax_amount))

        if not discount.is_finite() or not tax.is_finite():
            raise ValueError("Invalid discount or tax.")

        if discount < 0 or tax < 0:
            raise ValueError("Discount and tax cannot be negative.")

        sale = Sale(
            invoice_number=invoice_number.strip(),
            customer=customer,
            discount_amount=discount,
            tax_amount=tax,
            notes=notes,
            created_by_id=created_by_id
        )

        subtotal = Decimal("0.00")

        for item in items:
            product_id = int(item["product_id"])
            quantity = int(item["quantity"])
            unit_price = Decimal(str(item["unit_price"]))

            product = db.session.get(Product, product_id)

            if product is None or not product.is_active:
                raise ValueError("Invalid or inactive product.")

            if quantity <= 0:
                raise ValueError("Quantity must be greater than zero.")

            if not unit_price.is_finite() or unit_price < 0:
                raise ValueError("Invalid unit price.")

            line_total = Decimal(quantity) * unit_price
            subtotal += line_total

            sale.items.append(
                SaleItem(
                    product=product,
                    quantity=quantity,
                    unit_price=unit_price,
                    line_total=line_total
                )
            )

        if discount > subtotal:
            raise ValueError("Discount cannot exceed subtotal.")

        sale.subtotal = subtotal
        sale.total_amount = subtotal - discount + tax

        db.session.add(sale)
        db.session.commit()

        return sale

    except (ValueError, InvalidOperation, TypeError, KeyError):
        db.session.rollback()
        raise
    except Exception:
        db.session.rollback()
        raise


def complete_sale(sale_id):
    try:
        sale = db.session.execute(
            db.select(Sale)
            .where(Sale.id == sale_id)
            .with_for_update()
        ).scalar_one_or_none()

        if sale is None:
            raise ValueError("Sale not found.")

        if sale.status != "draft":
            raise ValueError("Only draft sales can be completed.")

        if not sale.items:
            raise ValueError("Sale has no items.")

        product_ids = sorted({item.product_id for item in sale.items})

        locked_products = db.session.execute(
            db.select(Product)
            .where(Product.id.in_(product_ids))
            .order_by(Product.id)
            .with_for_update()
        ).scalars().all()

        products = {product.id: product for product in locked_products}

        for item in sale.items:
            product = products.get(item.product_id)

            if product is None or not product.is_active:
                raise ValueError("A sale product is missing or inactive.")

            if product.stock_quantity < item.quantity:
                raise ValueError(
                    f"Insufficient stock for {product.name}. "
                    f"Available: {product.stock_quantity}, "
                    f"Required: {item.quantity}."
                )

        for item in sale.items:
            products[item.product_id].stock_quantity -= item.quantity

        sale.status = "completed"
        db.session.commit()

        return sale

    except Exception:
        db.session.rollback()
        raise
