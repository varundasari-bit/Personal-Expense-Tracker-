"""Interactive personal expense tracker with EDA and monthly forecasting."""

from pathlib import Path

import pandas as pd

try:
    from sklearn.linear_model import LinearRegression
except ImportError:
    LinearRegression = None


SCRIPT_DIR = Path(__file__).resolve().parent
DATA_FILE = SCRIPT_DIR / "expense_tracker" / "expenses.csv"
if not DATA_FILE.parent.exists():
    DATA_FILE = SCRIPT_DIR / "expenses.csv"
CATEGORIES = (
    "Food",
    "Travel",
    "Shopping",
    "Bills",
    "Entertainment",
    "Health",
    "Other",
)
COLUMNS = ["date", "category", "amount"]


def load_expenses():
    """Load saved expenses, or return an empty table with the expected columns."""
    if not DATA_FILE.exists():
        return pd.DataFrame(columns=COLUMNS)

    try:
        expenses = pd.read_csv(DATA_FILE)
    except (pd.errors.EmptyDataError, pd.errors.ParserError) as error:
        raise ValueError(f"Could not read {DATA_FILE}: {error}") from error

    missing = set(COLUMNS) - set(expenses.columns)
    if missing:
        raise ValueError(
            f"{DATA_FILE} is missing required columns: {', '.join(sorted(missing))}"
        )

    expenses = expenses[COLUMNS].copy()
    expenses["date"] = pd.to_datetime(expenses["date"], errors="coerce")
    expenses["amount"] = pd.to_numeric(expenses["amount"], errors="coerce")
    expenses["category"] = expenses["category"].astype("string").str.strip()
    expenses = expenses.dropna(subset=COLUMNS)
    return expenses[expenses["amount"] > 0]


def collect_expenses(expenses):
    """Prompt for expenses and append valid entries to the saved CSV."""
    print("\nEnter expenses. Leave the date blank to finish.")
    print("Date format: YYYY-MM-DD. Categories:", ", ".join(CATEGORIES))

    while True:
        date_text = input("\nDate (YYYY-MM-DD, blank to finish): ").strip()
        if not date_text:
            break

        try:
            expense_date = pd.to_datetime(
                date_text, format="%Y-%m-%d", errors="raise"
            )
        except ValueError:
            print("Please enter a valid date in YYYY-MM-DD format.")
            continue

        category = input("Category: ").strip().title()
        if not category:
            print("Category cannot be blank.")
            continue

        try:
            amount = float(input("Amount: ").strip().replace(",", ""))
        except ValueError:
            print("Please enter a numeric amount.")
            continue
        if not pd.notna(amount) or amount <= 0:
            print("Amount must be greater than zero.")
            continue

        expenses.loc[len(expenses)] = [expense_date, category, amount]
        print(f"Added {category}: {amount:.2f} on {expense_date:%Y-%m-%d}.")

    if not expenses.empty:
        DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
        saved = expenses.copy()
        saved["date"] = saved["date"].dt.strftime("%Y-%m-%d")
        saved.to_csv(DATA_FILE, index=False)
        print(f"\nSaved {len(expenses)} expense(s) to {DATA_FILE}.")
    return expenses


def run_eda(expenses):
    """Print descriptive statistics and grouped spending summaries."""
    if expenses.empty:
        print("\nNo expenses available for analysis yet.")
        return None

    data = expenses.copy()
    data["month"] = data["date"].dt.to_period("M")
    category_totals = data.groupby("category")["amount"].sum().sort_values(
        ascending=False
    )
    monthly_totals = data.groupby("month")["amount"].sum().sort_index()

    print("\n--- Basic EDA ---")
    print(f"Number of expenses: {len(data)}")
    print(f"Date range: {data['date'].min():%Y-%m-%d} to {data['date'].max():%Y-%m-%d}")
    print(f"Total spending: {data['amount'].sum():.2f}")
    print(f"Average expense: {data['amount'].mean():.2f}")
    print(f"Median expense: {data['amount'].median():.2f}")
    print("\nAmount summary:")
    print(data["amount"].describe().round(2).to_string())
    print("\nSpending by category:")
    print(category_totals.round(2).to_string())
    print("\nSpending by month:")
    print(monthly_totals.round(2).to_string())
    print(f"\nHighest spending category: {category_totals.idxmax()}")
    return monthly_totals


def forecast_next_month(monthly_totals):
    """Fit a linear-regression trend to monthly totals and forecast one month ahead."""
    if LinearRegression is None:
        print("\nMonthly forecast skipped: install scikit-learn to use the ML model.")
        return
    if monthly_totals is None or len(monthly_totals) < 3:
        print("\nMonthly forecast needs at least 3 months of expense history.")
        return

    values = monthly_totals.to_numpy(dtype=float)
    model = LinearRegression()
    model.fit([[index] for index in range(len(values))], values)
    prediction = max(0.0, float(model.predict([[len(values)]])[0]))

    print("\n--- ML Forecast ---")
    print("Model: Linear Regression on monthly total spending")
    print(f"Estimated spending next month: {prediction:.2f}")
    print("This is a trend estimate based on recorded monthly totals.")


def main():
    try:
        expenses = load_expenses()
    except ValueError as error:
        print(error)
        return

    print("Personal Expense Tracker")
    expenses = collect_expenses(expenses)
    forecast_next_month(run_eda(expenses))


if __name__ == "__main__":
    main()
