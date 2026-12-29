from datetime import timedelta

from sqlalchemy import func

from app import db
from app.models.sale import Sale
from app.models.sale_item import SaleItem
from app.models.purchase import Purchase
from app.models.expense import Expense
from app.models.product import Product


def get_analytics_data(start_date, end_date):

    sales_query = Sale.query.filter(
        Sale.status == "completed",
        Sale.sale_date >= start_date,
        Sale.sale_date <= end_date
    )

    purchases_query = Purchase.query.filter(
        Purchase.status == "completed",
        Purchase.purchase_date >= start_date,
        Purchase.purchase_date <= end_date
    )

    expenses_query = Expense.query.filter(
        Expense.expense_date >= start_date,
        Expense.expense_date <= end_date
    )

    sales_total = (
        sales_query.with_entities(
            func.coalesce(func.sum(Sale.total_amount), 0)
        ).scalar()
    )

    purchase_total = (
        purchases_query.with_entities(
            func.coalesce(func.sum(Purchase.total_amount), 0)
        ).scalar()
    )

    expense_total = (
        expenses_query.with_entities(
            func.coalesce(func.sum(Expense.amount), 0)
        ).scalar()
    )

    invoice_count = sales_query.count()
    purchase_count = purchases_query.count()
    expense_count = expenses_query.count()

    # Daily sales
    daily_sales_rows = db.session.query(
        Sale.sale_date,
        func.sum(Sale.total_amount)
    ).filter(
        Sale.status == "completed",
        Sale.sale_date >= start_date,
        Sale.sale_date <= end_date
    ).group_by(
        Sale.sale_date
    ).all()

    # Daily purchases
    daily_purchase_rows = db.session.query(
        Purchase.purchase_date,
        func.sum(Purchase.total_amount)
    ).filter(
        Purchase.status == "completed",
        Purchase.purchase_date >= start_date,
        Purchase.purchase_date <= end_date
    ).group_by(
        Purchase.purchase_date
    ).all()

    # Daily expenses
    daily_expense_rows = db.session.query(
        Expense.expense_date,
        func.sum(Expense.amount)
    ).filter(
        Expense.expense_date >= start_date,
        Expense.expense_date <= end_date
    ).group_by(
        Expense.expense_date
    ).all()

    sales_map = {
        row[0]: float(row[1] or 0)
        for row in daily_sales_rows
    }

    purchase_map = {
        row[0]: float(row[1] or 0)
        for row in daily_purchase_rows
    }

    expense_map = {
        row[0]: float(row[1] or 0)
        for row in daily_expense_rows
    }

    labels = []
    sales_series = []
    purchase_series = []
    expense_series = []

    current_date = start_date

    while current_date <= end_date:
        labels.append(current_date.strftime("%d %b"))

        sales_series.append(
            sales_map.get(current_date, 0)
        )

        purchase_series.append(
            purchase_map.get(current_date, 0)
        )

        expense_series.append(
            expense_map.get(current_date, 0)
        )

        current_date += timedelta(days=1)

    # Expense category analysis
    category_rows = db.session.query(
        Expense.category,
        func.sum(Expense.amount)
    ).filter(
        Expense.expense_date >= start_date,
        Expense.expense_date <= end_date
    ).group_by(
        Expense.category
    ).order_by(
        func.sum(Expense.amount).desc()
    ).all()

    expense_categories = [
        {
            "name": str(row[0]),
            "amount": float(row[1] or 0)
        }
        for row in category_rows
    ]

    # Top selling products
    product_rows = db.session.query(
        Product.name,
        func.sum(SaleItem.quantity),
        func.sum(SaleItem.line_total)
    ).join(
        SaleItem,
        SaleItem.product_id == Product.id
    ).join(
        Sale,
        Sale.id == SaleItem.sale_id
    ).filter(
        Sale.status == "completed",
        Sale.sale_date >= start_date,
        Sale.sale_date <= end_date
    ).group_by(
        Product.id,
        Product.name
    ).order_by(
        func.sum(SaleItem.quantity).desc()
    ).limit(8).all()

    top_products = [
        {
            "name": str(row[0]),
            "quantity": int(row[1] or 0),
            "revenue": float(row[2] or 0)
        }
        for row in product_rows
    ]

    return {
        "sales_total": float(sales_total or 0),
        "purchase_total": float(purchase_total or 0),
        "expense_total": float(expense_total or 0),

        "invoice_count": invoice_count,
        "purchase_count": purchase_count,
        "expense_count": expense_count,

        "labels": labels,
        "sales_series": sales_series,
        "purchase_series": purchase_series,
        "expense_series": expense_series,

        "expense_categories": expense_categories,
        "top_products": top_products
    }
