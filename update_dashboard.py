from pathlib import Path
from datetime import date
import calendar
import re
import shutil

root = Path.cwd()

service_file = root / "app/services/dashboard.py"
route_file = root / "app/__init__.py"
template_file = root / "app/templates/index.html"
css_file = root / "app/static/css/style.css"

# 1. Backups
backup_dir = root / "backups/dashboard_redesign"
backup_dir.mkdir(parents=True, exist_ok=True)

for file in [service_file, route_file, template_file, css_file]:
    shutil.copy2(file, backup_dir / file.name)

print("Backups created:", backup_dir)

# 2. Dashboard service: preserve existing KPIs and add real monthly sales
service_code = '''from datetime import date
import calendar

from sqlalchemy import func

from app import db
from app.models.sale import Sale
from app.models.purchase import Purchase
from app.models.expense import Expense
from app.models.customer import Customer
from app.models.product import Product


def get_dashboard_data():
    total_sales = db.session.query(
        func.coalesce(func.sum(Sale.total_amount), 0)
    ).filter(
        Sale.status == "completed"
    ).scalar()

    total_purchases = db.session.query(
        func.coalesce(func.sum(Purchase.total_amount), 0)
    ).scalar()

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
        "total_expenses": total_expenses,
        "total_customers": total_customers,
        "total_products": total_products,
        "low_stock_products": low_stock_products,
        "recent_sales": recent_sales,
        "monthly_sales": monthly_sales
    }
'''

service_file.write_text(service_code, encoding="utf-8")

# 3. Pass monthly data from existing dashboard route
route_text = route_file.read_text(encoding="utf-8")

old_route = '''        return render_template(
            "index.html",
            dashboard=dashboard,
            recent_sales=recent_sales
        )'''

new_route = '''        return render_template(
            "index.html",
            dashboard=dashboard,
            recent_sales=recent_sales,
            monthly_sales=dashboard["monthly_sales"]
        )'''

if old_route not in route_text:
    raise RuntimeError(
        "Dashboard route pattern not found. No route changes were made."
    )

route_text = route_text.replace(old_route, new_route, 1)
route_file.write_text(route_text, encoding="utf-8")

# 4. Replace dashboard cards section only. Sidebar and header remain untouched.
template = template_file.read_text(encoding="utf-8")

start_marker = "<!-- Premium KPI Summary Cards -->"
end_marker = "<!-- Recent Transactions -->"

start = template.find(start_marker)
end = template.find(end_marker, start)

if start == -1 or end == -1:
    raise RuntimeError(
        "Dashboard section markers not found. Template was not changed."
    )

new_dashboard = r'''<!-- Compact KPI Summary -->
<section class="row g-3 dashboard-kpi-row mb-4">

    <div class="col-xl-3 col-sm-6">
        <div class="mini-kpi mini-sales">
            <div class="mini-kpi-icon">
                <svg viewBox="0 0 24 24"><path d="M3 17l6-6 4 4 8-9"/><path d="M15 6h6v6"/></svg>
            </div>
            <div>
                <p>Total Sales</p>
                <h4>{{ "%.2f"|format(dashboard.total_sales|float) }}</h4>
            </div>
        </div>
    </div>

    <div class="col-xl-3 col-sm-6">
        <div class="mini-kpi mini-purchases">
            <div class="mini-kpi-icon">
                <svg viewBox="0 0 24 24"><path d="M3 7h18l-2 13H5L3 7z"/><path d="M8 7l4-4 4 4"/></svg>
            </div>
            <div>
                <p>Total Purchases</p>
                <h4>{{ "%.2f"|format(dashboard.total_purchases|float) }}</h4>
            </div>
        </div>
    </div>

    <div class="col-xl-3 col-sm-6">
        <div class="mini-kpi mini-customers">
            <div class="mini-kpi-icon">
                <svg viewBox="0 0 24 24"><circle cx="9" cy="8" r="4"/><path d="M2 20c0-4 3-6 7-6s7 2 7 6"/></svg>
            </div>
            <div>
                <p>Total Customers</p>
                <h4>{{ dashboard.total_customers }}</h4>
            </div>
        </div>
    </div>

    <div class="col-xl-3 col-sm-6">
        <div class="mini-kpi mini-products">
            <div class="mini-kpi-icon">
                <svg viewBox="0 0 24 24"><path d="M12 3l9 5-9 5-9-5 9-5z"/><path d="M3 8v9l9 5 9-5V8"/></svg>
            </div>
            <div>
                <p>Total Products</p>
                <h4>{{ dashboard.total_products }}</h4>
            </div>
        </div>
    </div>

</section>

<!-- Main Dashboard Analytics -->
<section class="row g-3 mb-4">

    <!-- Total Sales Feature Card -->
    <div class="col-xl-3 col-lg-4">
        <div class="sales-feature-card h-100">
            <div class="feature-card-heading">
                <span>Total Sales</span>
                <span class="feature-status-dot"></span>
            </div>

            <p class="feature-caption">Completed sales revenue</p>

            <h2 class="feature-sales-value">
                {{ "%.2f"|format(dashboard.total_sales|float) }}
            </h2>

            <div class="sales-gauge-wrap">
                <div class="sales-gauge">
                    <div class="sales-gauge-inner">
                        <svg viewBox="0 0 24 24">
                            <path d="M3 17l6-6 4 4 8-9"/>
                            <path d="M15 6h6v6"/>
                        </svg>
                    </div>
                </div>
            </div>

            <div class="feature-footer">
                <span>Business overview</span>
                <span>All-time</span>
            </div>
        </div>
    </div>

    <!-- Secondary KPI Cards -->
    <div class="col-xl-3 col-lg-4">
        <div class="secondary-kpi-stack">

            <div class="secondary-kpi-card expense-panel">
                <div class="secondary-kpi-top">
                    <div>
                        <p>Total Expenses</p>
                        <h3>{{ "%.2f"|format(dashboard.total_expenses|float) }}</h3>
                    </div>
                    <div class="secondary-kpi-icon">
                        <svg viewBox="0 0 24 24">
                            <rect x="3" y="5" width="18" height="14" rx="2"/>
                            <path d="M3 9h18m-13 5h4"/>
                        </svg>
                    </div>
                </div>
                <span class="secondary-kpi-note">Recorded business expenses</span>
            </div>

            <div class="secondary-kpi-card stock-panel">
                <div class="secondary-kpi-top">
                    <div>
                        <p>Low Stock Products</p>
                        <h3>{{ dashboard.low_stock_products }}</h3>
                    </div>
                    <div class="secondary-kpi-icon">
                        <svg viewBox="0 0 24 24">
                            <path d="M12 3L2.8 19h18.4L12 3z"/>
                            <path d="M12 9v4m0 3h.01"/>
                        </svg>
                    </div>
                </div>
                <span class="secondary-kpi-note">Products at or below reorder level</span>
            </div>

        </div>
    </div>

    <!-- Monthly Sales Chart -->
    <div class="col-xl-6 col-lg-12">
        <div class="analytics-card h-100">
            <div class="analytics-heading">
                <div>
                    <h5>Sales Analytics</h5>
                    <p>Monthly completed sales · Last 6 months</p>
                </div>
                <span class="analytics-icon">
                    <svg viewBox="0 0 24 24">
                        <path d="M4 19V5m0 14h17"/>
                        <path d="M8 15v-4m5 4V7m5 8V4"/>
                    </svg>
                </span>
            </div>

            <div class="sales-chart">
                {% for item in monthly_sales %}
                <div class="chart-column">
                    <div class="chart-value">
                        {% if item.total > 0 %}
                            {{ "%.0f"|format(item.total) }}
                        {% else %}
                            0
                        {% endif %}
                    </div>
                    <div class="chart-bar-area">
                        <div
                            class="chart-bar {% if item.total == 0 %}chart-bar-empty{% endif %}"
                            style="height: {{ item.height }}%;"
                            title="{{ item.label }}: {{ '%.2f'|format(item.total) }}"
                        ></div>
                    </div>
                    <span class="chart-month">{{ item.label }}</span>
                </div>
                {% endfor %}
            </div>

            <div class="chart-footer">
                <span><i></i> Completed sales revenue</span>
                <span>Actual database records</span>
            </div>
        </div>
    </div>

</section>

'''

template = template[:start] + new_dashboard + template[end:]
template_file.write_text(template, encoding="utf-8")

# 5. Append dashboard-only styling. Existing sidebar CSS is not replaced.
dashboard_css = r'''

/* =========================================
   PREMIUM DASHBOARD REDESIGN
========================================= */

.main-content {
    padding: 27px 30px;
    background: #f5f7fb;
    min-height: 100vh;
}

.dashboard-title {
    font-size: 27px;
    font-weight: 750;
    letter-spacing: -.6px;
    margin-bottom: 5px;
}

.main-content header p {
    margin-bottom: 0;
    font-size: 13px;
}

.main-content header .badge {
    border-radius: 9px;
    font-weight: 600;
    padding: 9px 13px !important;
    background: #2878e5 !important;
}

/* Top compact KPI cards */
.mini-kpi {
    min-height: 102px;
    background: #fff;
    border: 1px solid #edf1f7;
    border-radius: 14px;
    padding: 17px 18px;
    display: flex;
    align-items: center;
    gap: 14px;
    position: relative;
    overflow: hidden;
    box-shadow: 0 5px 18px rgba(25, 45, 75, .045);
    transition: transform .2s ease, box-shadow .2s ease;
}

.mini-kpi:hover,
.secondary-kpi-card:hover {
    transform: translateY(-3px);
    box-shadow: 0 10px 25px rgba(25, 45, 75, .09);
}

.mini-kpi::after {
    content: "";
    width: 78px;
    height: 78px;
    position: absolute;
    right: -28px;
    top: -31px;
    border-radius: 50%;
    background: var(--mini-soft);
}

.mini-kpi-icon {
    width: 43px;
    height: 43px;
    min-width: 43px;
    border-radius: 13px;
    background: var(--mini-soft);
    color: var(--mini-color);
    display: flex;
    align-items: center;
    justify-content: center;
    position: relative;
    z-index: 1;
}

.mini-kpi-icon svg,
.secondary-kpi-icon svg,
.analytics-icon svg {
    width: 21px;
    height: 21px;
    fill: none;
    stroke: currentColor;
    stroke-width: 1.8;
    stroke-linecap: round;
    stroke-linejoin: round;
}

.mini-kpi p {
    color: #7b879a;
    font-size: 12px;
    font-weight: 600;
    margin: 0 0 6px;
    position: relative;
    z-index: 1;
}

.mini-kpi h4 {
    color: #172b4d;
    font-size: clamp(18px, 1.5vw, 23px);
    font-weight: 750;
    letter-spacing: -.5px;
    margin: 0;
    overflow-wrap: anywhere;
    position: relative;
    z-index: 1;
}

.mini-sales { --mini-color: #2878e5; --mini-soft: #eaf2ff; }
.mini-purchases { --mini-color: #079bb5; --mini-soft: #e5f8fb; }
.mini-customers { --mini-color: #219b70; --mini-soft: #e8f7f0; }
.mini-products { --mini-color: #4776c7; --mini-soft: #edf2fc; }

/* Main sales feature card */
.sales-feature-card {
    min-height: 340px;
    padding: 23px 22px 18px;
    border-radius: 17px;
    color: #fff;
    overflow: hidden;
    position: relative;
    background: linear-gradient(145deg, #246bd0 0%, #1553ad 58%, #123f8d 100%);
    box-shadow: 0 10px 27px rgba(31, 91, 177, .19);
}

.sales-feature-card::before,
.sales-feature-card::after {
    content: "";
    position: absolute;
    border: 1px solid rgba(255,255,255,.10);
    border-radius: 50%;
    pointer-events: none;
}

.sales-feature-card::before {
    width: 220px;
    height: 220px;
    right: -105px;
    top: -100px;
}

.sales-feature-card::after {
    width: 155px;
    height: 155px;
    right: -72px;
    top: -67px;
}

.feature-card-heading {
    display: flex;
    justify-content: space-between;
    align-items: center;
    font-size: 14px;
    font-weight: 650;
    position: relative;
    z-index: 1;
}

.feature-status-dot {
    width: 8px;
    height: 8px;
    background: #62e2bd;
    border-radius: 50%;
    box-shadow: 0 0 0 5px rgba(98,226,189,.14);
}

.feature-caption {
    color: rgba(255,255,255,.72);
    font-size: 11px;
    margin: 7px 0 10px;
    position: relative;
    z-index: 1;
}

.feature-sales-value {
    font-size: clamp(25px, 2.2vw, 32px);
    font-weight: 750;
    letter-spacing: -.8px;
    overflow-wrap: anywhere;
    margin: 0;
    position: relative;
    z-index: 1;
}

.sales-gauge-wrap {
    display: flex;
    justify-content: center;
    padding: 15px 0 13px;
    position: relative;
    z-index: 1;
}

.sales-gauge {
    width: 112px;
    height: 112px;
    border-radius: 50%;
    display: grid;
    place-items: center;
    background: conic-gradient(
        #70e1d0 0deg,
        #70e1d0 245deg,
        rgba(255,255,255,.19) 245deg,
        rgba(255,255,255,.19) 360deg
    );
    position: relative;
}

.sales-gauge::before {
    content: "";
    position: absolute;
    inset: 9px;
    border-radius: 50%;
    background: #1958b1;
}

.sales-gauge-inner {
    width: 54px;
    height: 54px;
    border-radius: 50%;
    display: grid;
    place-items: center;
    position: relative;
    z-index: 1;
    background: rgba(255,255,255,.10);
    color: #fff;
}

.sales-gauge-inner svg {
    width: 27px;
    height: 27px;
    fill: none;
    stroke: currentColor;
    stroke-width: 1.7;
    stroke-linecap: round;
    stroke-linejoin: round;
}

.feature-footer {
    border-top: 1px solid rgba(255,255,255,.16);
    padding-top: 13px;
    display: flex;
    justify-content: space-between;
    color: rgba(255,255,255,.76);
    font-size: 10px;
    position: relative;
    z-index: 1;
}

/* Center stacked KPI cards */
.secondary-kpi-stack {
    display: flex;
    flex-direction: column;
    gap: 15px;
    height: 100%;
}

.secondary-kpi-card {
    flex: 1;
    min-height: 160px;
    border: 1px solid #edf1f7;
    border-radius: 16px;
    background: #fff;
    padding: 21px 20px;
    box-shadow: 0 5px 18px rgba(25,45,75,.045);
    transition: transform .2s ease, box-shadow .2s ease;
}

.secondary-kpi-top {
    display: flex;
    align-items: flex-start;
    justify-content: space-between;
    gap: 10px;
}

.secondary-kpi-card p {
    color: #7b879a;
    font-size: 12px;
    font-weight: 650;
    margin: 0 0 9px;
}

.secondary-kpi-card h3 {
    color: #172b4d;
    font-size: clamp(22px, 1.8vw, 28px);
    font-weight: 750;
    letter-spacing: -.5px;
    margin: 0;
    overflow-wrap: anywhere;
}

.secondary-kpi-icon {
    width: 40px;
    height: 40px;
    min-width: 40px;
    border-radius: 12px;
    display: grid;
    place-items: center;
}

.expense-panel .secondary-kpi-icon {
    color: #d58a24;
    background: #fff5e6;
}

.stock-panel .secondary-kpi-icon {
    color: #dc7b36;
    background: #fff0e7;
}

.secondary-kpi-note {
    display: block;
    color: #98a2b2;
    font-size: 10px;
    margin-top: 20px;
}

/* Sales analytics chart */
.analytics-card {
    min-height: 340px;
    border: 1px solid #edf1f7;
    border-radius: 17px;
    background: #fff;
    padding: 22px 23px 17px;
    box-shadow: 0 5px 18px rgba(25,45,75,.045);
}

.analytics-heading {
    display: flex;
    justify-content: space-between;
    align-items: center;
}

.analytics-heading h5 {
    color: #172b4d;
    font-size: 16px;
    font-weight: 750;
    margin: 0 0 5px;
}

.analytics-heading p {
    color: #98a2b2;
    font-size: 11px;
    margin: 0;
}

.analytics-icon {
    width: 39px;
    height: 39px;
    display: grid;
    place-items: center;
    border-radius: 12px;
    background: #eaf2ff;
    color: #2878e5;
}

.sales-chart {
    height: 210px;
    display: flex;
    align-items: stretch;
    gap: 12px;
    padding: 17px 2px 0;
}

.chart-column {
    flex: 1;
    min-width: 0;
    display: flex;
    flex-direction: column;
    align-items: center;
}

.chart-value {
    height: 19px;
    color: #8793a5;
    font-size: 9px;
    font-weight: 650;
    white-space: nowrap;
}

.chart-bar-area {
    height: 151px;
    width: 100%;
    display: flex;
    align-items: flex-end;
    justify-content: center;
    border-bottom: 1px solid #e9eef5;
    background: repeating-linear-gradient(
        to top,
        transparent 0,
        transparent 36px,
        #f1f4f8 37px,
        transparent 38px
    );
}

.chart-bar {
    width: min(30px, 65%);
    min-height: 0;
    border-radius: 7px 7px 2px 2px;
    background: linear-gradient(180deg, #48c5d7 0%, #2878e5 100%);
    box-shadow: 0 4px 10px rgba(40,120,229,.13);
    transition: height .3s ease;
}

.chart-bar-empty {
    background: #edf1f6;
    box-shadow: none;
}

.chart-month {
    color: #8793a5;
    font-size: 10px;
    font-weight: 600;
    margin-top: 9px;
}

.chart-footer {
    border-top: 1px solid #f0f2f6;
    padding-top: 12px;
    margin-top: 4px;
    display: flex;
    justify-content: space-between;
    gap: 8px;
    color: #98a2b2;
    font-size: 9px;
}

.chart-footer i {
    display: inline-block;
    width: 7px;
    height: 7px;
    background: #2878e5;
    border-radius: 50%;
    margin-right: 5px;
}

/* Recent transactions */
.table-card {
    border: 1px solid #edf1f7 !important;
    border-radius: 16px !important;
    background: #fff;
    box-shadow: 0 5px 18px rgba(25,45,75,.045) !important;
}

.table-card h5 {
    color: #172b4d;
    font-weight: 750;
    font-size: 16px;
}

.table-card .table {
    margin-bottom: 0;
    vertical-align: middle;
}

.table-card thead th {
    color: #8390a3;
    background: #f8fafd;
    border-bottom: 1px solid #edf1f7;
    font-size: 10px;
    font-weight: 700;
    letter-spacing: .45px;
    text-transform: uppercase;
    padding: 13px 12px;
}

.table-card tbody td {
    color: #536176;
    font-size: 12px;
    padding: 14px 12px;
    border-color: #f0f3f7;
}

.table-card tbody tr:last-child td {
    border-bottom: 0;
}

.table-card tbody td:first-child {
    color: #2878e5;
    font-weight: 650;
}

.table-card .badge {
    border-radius: 20px;
    padding: 6px 10px;
    font-size: 10px;
    font-weight: 600;
}

/* Responsive */
@media (max-width: 991px) {
    .main-content {
        padding: 22px 18px;
    }

    .sales-feature-card {
        min-height: 320px;
    }

    .secondary-kpi-stack {
        flex-direction: row;
    }

    .secondary-kpi-card {
        min-width: 0;
    }
}

@media (max-width: 575px) {
    .main-content {
        padding: 17px 12px;
    }

    .main-content header {
        align-items: flex-start !important;
    }

    .dashboard-title {
        font-size: 23px;
    }

    .main-content header .badge {
        font-size: 10px;
    }

    .secondary-kpi-stack {
        flex-direction: column;
    }

    .secondary-kpi-card {
        min-height: 135px;
    }

    .analytics-card {
        padding: 18px 14px;
    }

    .sales-chart {
        gap: 5px;
    }

    .chart-value {
        font-size: 8px;
    }

    .chart-footer {
        font-size: 8px;
    }

    .table-card {
        padding: 17px !important;
    }
}
'''

css_text = css_file.read_text(encoding="utf-8")
if "PREMIUM DASHBOARD REDESIGN" not in css_text:
    css_file.write_text(css_text + dashboard_css, encoding="utf-8")

print("Dashboard service updated.")
print("Dashboard route updated.")
print("Dashboard template updated.")
print("Dashboard CSS updated.")
print("Sidebar and header markup preserved.")
