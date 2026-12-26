from pathlib import Path
import re

route_path = Path("app/routes/expenses.py")
template_path = Path("app/templates/expenses/index.html")

route_code = '''from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import current_user
from decimal import InvalidOperation

from app.models.expense import Expense
from app.models.user import User
from app.services.expenses import (
    create_expense,
    update_expense,
    get_expense,
    delete_expense
)

expenses_bp = Blueprint("expenses", __name__, url_prefix="/expenses")


@expenses_bp.route("/")
def index():
    expenses = Expense.query.order_by(
        Expense.expense_date.desc(),
        Expense.id.desc()
    ).all()

    employees = User.query.filter_by(
        is_active=True
    ).order_by(User.full_name.asc()).all()

    return render_template(
        "expenses/index.html",
        expenses=expenses,
        employees=employees
    )


@expenses_bp.route("/add", methods=["GET", "POST"])
def add():
    if request.method == "POST":
        try:
            create_expense(
                title=request.form.get("title"),
                category=request.form.get("category"),
                amount=request.form.get("amount"),
                expense_date=request.form.get("expense_date") or None,
                payment_method=request.form.get("payment_method"),
                description=request.form.get("description"),
                created_by_id=current_user.id
            )
            flash("Expense added successfully.", "success")
            return redirect(url_for("expenses.index"))

        except (ValueError, TypeError, InvalidOperation) as error:
            flash(str(error), "danger")

    return render_template("expenses/form.html", expense=None)


@expenses_bp.route("/edit/<int:expense_id>", methods=["GET", "POST"])
def edit(expense_id):
    expense = get_expense(expense_id)

    if expense is None:
        flash("Expense not found.", "danger")
        return redirect(url_for("expenses.index"))

    if request.method == "POST":
        try:
            update_expense(
                expense_id,
                title=request.form.get("title"),
                category=request.form.get("category"),
                amount=request.form.get("amount"),
                expense_date=request.form.get("expense_date"),
                payment_method=request.form.get("payment_method"),
                description=request.form.get("description")
            )
            flash("Expense updated successfully.", "success")
            return redirect(url_for("expenses.index"))

        except (ValueError, TypeError, InvalidOperation) as error:
            flash(str(error), "danger")

    return render_template("expenses/form.html", expense=expense)


@expenses_bp.route("/delete/<int:expense_id>", methods=["POST"])
def delete(expense_id):
    try:
        delete_expense(expense_id)
        flash("Expense deleted successfully.", "success")
    except ValueError as error:
        flash(str(error), "danger")

    return redirect(url_for("expenses.index"))
'''

route_path.write_text(route_code, encoding="utf-8")

html = template_path.read_text(encoding="utf-8")

def replace_once(old, new, label):
    global html
    count = html.count(old)
    if count < 1:
        raise RuntimeError(
            f"Could not safely update {label}: expected 1 match, found {count}"
        )
    html = html.replace(old, new)

replace_once(
    '<select id="paymentFilter" aria-label="Filter by payment method">\n'
    '                        <option value="">All Payment Methods</option>\n'
    '                    </select>',
    '<select id="paymentFilter" aria-label="Filter by payment method">\n'
    '                        <option value="">All Payment Methods</option>\n'
    '                    </select>\n\n'
    '                    <select id="employeeFilter" aria-label="Filter by employee">\n'
    '                        <option value="">All Employees</option>\n'
    '                        {% for employee in employees %}\n'
    '                        <option value="{{ employee.id }}">{{ employee.full_name }}</option>\n'
    '                        {% endfor %}\n'
    '                    </select>',
    "employee filter dropdown"
)

replace_once(
    '<th>Payment</th>\n'
    '                                <th>Description</th>',
    '<th>Payment</th>\n'
    '                                <th>Employee</th>\n'
    '                                <th>Description</th>',
    "employee table heading"
)

replace_once(
    '<td>\n'
    '                                    <span class="payment-badge">\n'
    '                                        {{ expense.payment_method }}\n'
    '                                    </span>\n'
    '                                </td>\n\n'
    '                                <td>\n'
    '                                    <span class="expense-description"',
    '<td>\n'
    '                                    <span class="payment-badge">\n'
    '                                        {{ expense.payment_method }}\n'
    '                                    </span>\n'
    '                                </td>\n\n'
    '                                <td data-employee-id="{{ expense.created_by_id or \'\' }}">\n'
    '                                    {{ expense.created_by.full_name if expense.created_by else "Not assigned" }}\n'
    '                                </td>\n\n'
    '                                <td>\n'
    '                                    <span class="expense-description"',
    "employee table cell"
)

replace_once(
    'colspan="8"',
    'colspan="9"',
    "empty row column count"
)

replace_once(
    '<h3 class="summary-amount">\n'
    '                        Rs. {{ "%.2f"|format(expenses|sum(attribute=\'amount\')) }}\n'
    '                    </h3>\n'
    '                    <div class="summary-caption">\n'
    '                        Total value of all listed expense records\n'
    '                    </div>',
    '<h3 class="summary-amount" id="expenseSummaryAmount">\n'
    '                        Rs. {{ "%.2f"|format(expenses|sum(attribute=\'amount\')) }}\n'
    '                    </h3>\n'
    '                    <div class="summary-caption" id="expenseSummaryCaption">\n'
    '                        Total value of all listed expense records\n'
    '                    </div>',
    "dynamic employee summary"
)

replace_once(
    'min-width: 950px;',
    'min-width: 1100px;',
    "table width"
)

script = r"""<script>
document.addEventListener("DOMContentLoaded", function () {
    const rows = Array.from(document.querySelectorAll(".expense-row"));
    const search = document.getElementById("expenseSearch");
    const categoryFilter = document.getElementById("categoryFilter");
    const paymentFilter = document.getElementById("paymentFilter");
    const employeeFilter = document.getElementById("employeeFilter");
    const filterToggle = document.getElementById("filterToggle");
    const filterPanel = document.getElementById("filterPanel");
    const prevButton = document.getElementById("prevPage");
    const nextButton = document.getElementById("nextPage");
    const pageNumbers = document.getElementById("pageNumbers");
    const pageInfo = document.getElementById("expensePageInfo");
    const emptyRow = document.getElementById("filteredEmptyRow");
    const summaryAmount = document.getElementById("expenseSummaryAmount");
    const summaryCaption = document.getElementById("expenseSummaryCaption");
    const pageSize = 7;

    let currentPage = 1;
    let filteredRows = [...rows];

    function cellText(row, index) {
        return (row.cells[index]?.textContent || "").trim().toLowerCase();
    }

    function populateFilter(select, values) {
        [...new Set(values.filter(Boolean))].sort().forEach(function (value) {
            const option = document.createElement("option");
            option.value = value.toLowerCase();
            option.textContent = value;
            select.appendChild(option);
        });
    }

    populateFilter(categoryFilter, rows.map(row => cellText(row, 2)));
    populateFilter(paymentFilter, rows.map(row => cellText(row, 5)));

    function updateSummary() {
        const employeeId = employeeFilter.value;
        let total = 0;

        rows.forEach(function (row) {
            const rowEmployeeId = row.cells[6]?.dataset.employeeId || "";
            if (!employeeId || rowEmployeeId === employeeId) {
                const amountText = row.cells[3]?.textContent || "";
                const amount = parseFloat(amountText.replace(/[^0-9.-]/g, ""));
                if (Number.isFinite(amount)) {
                    total += amount;
                }
            }
        });

        summaryAmount.textContent = "Rs. " + total.toFixed(2);

        if (employeeId) {
            const selected = employeeFilter.options[employeeFilter.selectedIndex];
            summaryCaption.textContent =
                "Total expenses recorded by " + selected.text;
        } else {
            summaryCaption.textContent = "Total value of all listed expense records";
        }
    }

    function updateTable() {
        const term = search.value.trim().toLowerCase();
        const category = categoryFilter.value;
        const payment = paymentFilter.value;
        const employeeId = employeeFilter.value;

        filteredRows = rows.filter(function (row) {
            const rowEmployeeId = row.cells[6]?.dataset.employeeId || "";

            const matchesSearch = row.textContent.toLowerCase().includes(term);
            const matchesCategory = !category || cellText(row, 2) === category;
            const matchesPayment = !payment || cellText(row, 5) === payment;
            const matchesEmployee = !employeeId || rowEmployeeId === employeeId;

            return matchesSearch && matchesCategory &&
                   matchesPayment && matchesEmployee;
        });

        currentPage = 1;
        renderPage();
        updateSummary();
    }

    function renderPage() {
        rows.forEach(row => row.style.display = "none");

        const total = filteredRows.length;
        const totalPages = Math.ceil(total / pageSize);

        if (totalPages > 0 && currentPage > totalPages) {
            currentPage = totalPages;
        }

        const start = (currentPage - 1) * pageSize;
        const visibleRows = filteredRows.slice(start, start + pageSize);

        visibleRows.forEach(row => row.style.display = "");

        emptyRow.style.display = total === 0 ? "" : "none";

        pageInfo.textContent = total === 0
            ? "Showing 0 expenses"
            : `Showing ${start + 1}–${Math.min(start + pageSize, total)} of ${total} expenses`;

        prevButton.disabled = currentPage <= 1;
        nextButton.disabled = currentPage >= totalPages || totalPages === 0;

        pageNumbers.innerHTML = "";

        for (let page = 1; page <= totalPages; page++) {
            const button = document.createElement("button");
            button.type = "button";
            button.className = "expense-page-btn" +
                (page === currentPage ? " active" : "");
            button.textContent = page;

            button.addEventListener("click", function () {
                currentPage = page;
                renderPage();
            });

            pageNumbers.appendChild(button);
        }
    }

    search.addEventListener("input", updateTable);
    categoryFilter.addEventListener("change", updateTable);
    paymentFilter.addEventListener("change", updateTable);
    employeeFilter.addEventListener("change", updateTable);

    filterToggle.addEventListener("click", function () {
        filterPanel.classList.toggle("show");
    });

    prevButton.addEventListener("click", function () {
        if (currentPage > 1) {
            currentPage--;
            renderPage();
        }
    });

    nextButton.addEventListener("click", function () {
        const totalPages = Math.ceil(filteredRows.length / pageSize);
        if (currentPage < totalPages) {
            currentPage++;
            renderPage();
        }
    });

    renderPage();
    updateSummary();
});
</script>"""

html, count = re.subn(
    r"<script>\s*document\.addEventListener\(\"DOMContentLoaded\".*?</script>",
    lambda match: script,
    html,
    count=1,
    flags=re.S
)

if count < 1:
    raise RuntimeError(f"Could not safely replace JavaScript block: {count} matches")

template_path.write_text(html, encoding="utf-8")

print("SUCCESS: Expense employee filter updated.")
print("Updated: app/routes/expenses.py")
print("Updated: app/templates/expenses/index.html")




