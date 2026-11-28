# Personal Expense Tracker

A Streamlit app for recording personal expenses and reviewing spending patterns. Expense entry, summaries, charts, and a monthly spending estimate are available from one dashboard.

## Features

- Add expenses with a date, category, and amount.
- Save entries automatically to a CSV file; no manual CSV editing is needed.
- Review total, average, and median spending, plus spending by category and month.
- Filter the dashboard by category and inspect or download matching entries.
- View a next-month spending estimate from a Linear Regression trend when at least three months of data are available.
- Run the same expense entry and summary workflow from the command line.

## Requirements

Python 3.11 or later is recommended. Install the dependencies from the project requirements file:

```powershell
py -m pip install -r expense_tracker/requirements.txt
```

## Start the Streamlit dashboard

From the project root, run:

```powershell
py -m streamlit run streamlit_app.py
```

Streamlit prints the local dashboard address in the terminal and usually opens it in your browser. Add entries from the sidebar form; the dashboard refreshes after saving.

## Data and reports

The dashboard and command-line program use `expense_tracker/expenses.csv`. The app creates the file when saving the first expense. Keep a copy of this file if you want to back up your expense history.

The category and monthly charts are drawn in the Streamlit dashboard. The forecast fits Linear Regression to historical monthly totals and extrapolates one month ahead; it is a simple trend estimate, not a budget guarantee.

## Command-line version

To enter expenses and print the summaries in a terminal instead, run:

```powershell
py expense_tracker.py
```

Enter each date as `YYYY-MM-DD`. Leave the date prompt blank when finished.

## Project files

```text
streamlit_app.py                 Streamlit user interface
expense_tracker.py               Data loading, entry, EDA, and forecast functions
expense_tracker/expenses.csv     Saved expense records
expense_tracker/requirements.txt  Python dependencies
```
