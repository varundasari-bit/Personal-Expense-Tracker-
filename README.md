# Personal Expense Tracker

A Streamlit app for recording expenses and reviewing a clear transaction history.

## Features

- Add expenses with a date, category, amount, and optional description.
- Review totals, transaction count, average, and largest expense for a selected period.
- Filter by date range, category, or description.
- Correct or delete transactions.
- Review category totals, transaction counts, and shares as numbers.
- Download the filtered transactions as CSV.
- See a monthly spending estimate when at least three months of expense history is available.

## Requirements and setup

Python 3.11 or later is recommended.

```powershell
py -m pip install -r expense_tracker/requirements.txt
```

## Run the dashboard

From the project root:

```powershell
py -m streamlit run streamlit_app.py
```

## Run the command-line version

```powershell
py expense_tracker.py
```

## Expense data

The app saves entries locally in expense_tracker/expenses.csv. The CSV is ignored by Git so personal expense records are not pushed to the repository. If the file is missing, it is created the first time an expense is saved.

## Monthly estimate

The app sums expenses by calendar month and uses Linear Regression on the monthly totals to estimate the next month. It uses each month's actual calendar position, so gaps in the recorded dates are respected. At least three months with recorded expenses are needed. The estimate is a rough planning reference, not a guaranteed budget.

## Project files

```text
streamlit_app.py                 Streamlit interface
expense_tracker.py               Data loading, EDA, and forecast functions
expense_tracker/expenses.csv     Local expense records (ignored by Git)
expense_tracker/requirements.txt  Python dependencies
.gitignore                       Local data, cache, and generated-file rules
```
