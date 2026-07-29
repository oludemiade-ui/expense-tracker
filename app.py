"""
Expense Tracker
A simple full-stack app using Flask + SQLite + HTML/CSS
Shows income/expense tracking with categories and summaries.
"""

from flask import Flask, render_template, request, redirect, url_for, flash
import sqlite3
from datetime import datetime
from pathlib import Path

app = Flask(__name__)
app.secret_key = "change-this-in-production"  # needed for flash messages

# Database path
DB_PATH = Path(__file__).parent / "expense_tracker.db"

# Predefined categories
INCOME_CATEGORIES = ["Salary", "Freelance", "Investment", "Gift", "Other Income"]
EXPENSE_CATEGORIES = [
    "Food & Dining",
    "Transport",
    "Housing",
    "Utilities",
    "Entertainment",
    "Shopping",
    "Health",
    "Education",
    "Subscriptions",
    "Other Expense",
]


def get_db():
    """Create a database connection with row factory for dict-like access."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Initialize the database using the schema file."""
    schema_path = Path(__file__).parent / "database" / "schema.sql"
    with get_db() as conn:
        with open(schema_path, "r") as f:
            conn.executescript(f.read())
        conn.commit()


# ---------- Routes ----------

@app.route("/")
def index():
    """Dashboard: summary + list of transactions with optional filters."""
    type_filter = request.args.get("type", "")
    category_filter = request.args.get("category", "")

    query = "SELECT * FROM transactions WHERE 1=1"
    params = []

    if type_filter in ("income", "expense"):
        query += " AND type = ?"
        params.append(type_filter)

    if category_filter:
        query += " AND category = ?"
        params.append(category_filter)

    query += " ORDER BY date DESC, id DESC"

    with get_db() as conn:
        transactions = conn.execute(query, params).fetchall()

        # Summary calculations
        totals = conn.execute("""
            SELECT
                COALESCE(SUM(CASE WHEN type = 'income' THEN amount ELSE 0 END), 0) as total_income,
                COALESCE(SUM(CASE WHEN type = 'expense' THEN amount ELSE 0 END), 0) as total_expense
            FROM transactions
        """).fetchone()

    total_income = totals["total_income"]
    total_expense = totals["total_expense"]
    balance = total_income - total_expense

    all_categories = sorted(set(INCOME_CATEGORIES + EXPENSE_CATEGORIES))

    return render_template(
        "index.html",
        transactions=transactions,
        total_income=total_income,
        total_expense=total_expense,
        balance=balance,
        type_filter=type_filter,
        category_filter=category_filter,
        all_categories=all_categories,
    )


@app.route("/add", methods=["GET", "POST"])
def add_transaction():
    """Add a new income or expense."""
    if request.method == "POST":
        t_type = request.form.get("type", "").strip()
        amount = request.form.get("amount", "").strip()
        category = request.form.get("category", "").strip()
        description = request.form.get("description", "").strip()
        date = request.form.get("date", "").strip()

        # Basic validation
        errors = []
        if t_type not in ("income", "expense"):
            errors.append("Please select a valid type.")
        try:
            amount_val = float(amount)
            if amount_val <= 0:
                errors.append("Amount must be greater than 0.")
        except ValueError:
            errors.append("Please enter a valid amount.")
            amount_val = 0

        if not category:
            errors.append("Please select a category.")
        if not date:
            errors.append("Please select a date.")

        if errors:
            for e in errors:
                flash(e, "error")
            return render_template(
                "add.html",
                income_categories=INCOME_CATEGORIES,
                expense_categories=EXPENSE_CATEGORIES,
                today=datetime.now().strftime("%Y-%m-%d"),
                form_data=request.form,
            )

        with get_db() as conn:
            conn.execute(
                """
                INSERT INTO transactions (type, amount, category, description, date)
                VALUES (?, ?, ?, ?, ?)
                """,
                (t_type, amount_val, category, description or None, date),
            )
            conn.commit()

        flash("Transaction added successfully!", "success")
        return redirect(url_for("index"))

    return render_template(
        "add.html",
        income_categories=INCOME_CATEGORIES,
        expense_categories=EXPENSE_CATEGORIES,
        today=datetime.now().strftime("%Y-%m-%d"),
        form_data={},
    )


@app.route("/delete/<int:transaction_id>", methods=["POST"])
def delete_transaction(transaction_id):
    """Delete a transaction."""
    with get_db() as conn:
        conn.execute("DELETE FROM transactions WHERE id = ?", (transaction_id,))
        conn.commit()
    flash("Transaction deleted.", "success")
    return redirect(url_for("index"))


# ---------- Run ----------

if __name__ == "__main__":
    init_db()
    print("Database ready. Starting Expense Tracker...")
    print("Open http://127.0.0.1:5000 in your browser")
    app.run(debug=True)
