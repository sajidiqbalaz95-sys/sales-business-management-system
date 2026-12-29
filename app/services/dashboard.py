from datetime import date
import calendar

from sqlalchemy import func

from app import db
from app.models.sale import Sale
from app.models.purchase import Purchase
from app.models.expense import Expense
from app.models.customer import Customer
from app.models.product import Product
from app.models.payment import Payment


def get_dashboard_data():
    total_sales = db.session.query(
        func.coalesce(func.sum(Sale.total_amount), 0)
    ).filter(
        Sale.status == "completed"
    ).scalar()

    total_purchases = db.session.query(
        func.coalesce(func.sum(Purchase.total_amount), 0)
    ).scalar()

    # Total payments made to suppliers.
    total_supplier_payments = db.session.query(
        func.coalesce(func.sum(Payment.amount), 0)
    ).filter(
        Payment.payment_type == "supplier"
    ).scalar()

    # Outstanding balance on completed purchase invoices.
    completed_purchase_total = db.session.query(
        func.coalesce(func.sum(Purchase.total_amount), 0)
    ).filter(
        Purchase.status == "completed"
    ).scalar()

    outstanding_payables = max(
        0.0,
        float(completed_purchase_total or 0)
        - float(total_supplier_payments or 0)
    )

    total_expenses = db.session.query(
        func.coalesce(func.sum(Expense.amount), 0)
    ).scalar()

    total_customers = Customer.query.filter_by(
        is_active=True
    ).count()

    total_products = Product.query.filter_by(
        is_active=True
    ).count()

    low_stock_products = Product.query.filter(
        Product.is_active.is_(True),
        Product.stock_quantity <= Product.reorder_level
    ).count()

    recent_sales = Sale.query.filter_by(
        status="completed"
    ).order_by(
        Sale.sale_date.desc(),
        Sale.created_at.desc()
    ).limit(5).all()

    # Last six calendar months, including the current month.
    today = date.today()
    first_month = today.replace(day=1)

    for _ in range(5):
        if first_month.month == 1:
            first_month = first_month.replace(
                year=first_month.year - 1,
                month=12
            )
        else:
            first_month = first_month.replace(
                month=first_month.month - 1
            )

    monthly_rows = db.session.query(
        func.extract("year", Sale.sale_date).label("sale_year"),
        func.extract("month", Sale.sale_date).label("sale_month"),
        func.coalesce(func.sum(Sale.total_amount), 0).label("sales_total")
    ).filter(
        Sale.status == "completed",
        Sale.sale_date >= first_month,
        Sale.sale_date <= today
    ).group_by(
        func.extract("year", Sale.sale_date),
        func.extract("month", Sale.sale_date)
    ).all()

    totals_by_month = {
        (int(row.sale_year), int(row.sale_month)): float(row.sales_total)
        for row in monthly_rows
    }

    monthly_sales = []
    current_month = first_month

    for _ in range(6):
        amount = totals_by_month.get(
            (current_month.year, current_month.month), 0.0
        )

        monthly_sales.append({
            "label": calendar.month_abbr[current_month.month],
            "total": amount
        })

        if current_month.month == 12:
            current_month = current_month.replace(
                year=current_month.year + 1,
                month=1
            )
        else:
            current_month = current_month.replace(
                month=current_month.month + 1
            )

    maximum = max((item["total"] for item in monthly_sales), default=0)

    for item in monthly_sales:
        item["height"] = (
            max(6, round(item["total"] / maximum * 100))
            if maximum > 0 and item["total"] > 0
            else 0
        )

    return {
        "total_sales": total_sales,
        "total_purchases": total_purchases,
        "total_supplier_payments": total_supplier_payments,
        "outstanding_payables": outstanding_payables,
        "total_expenses": total_expenses,
        "total_customers": total_customers,
        "total_products": total_products,
        "low_stock_products": low_stock_products,
        "recent_sales": recent_sales,
        "monthly_sales": monthly_sales
    }
