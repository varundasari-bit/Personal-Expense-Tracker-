"""Streamlit expense tracker focused on clear entry and a useful transaction ledger."""

from datetime import date

import numpy as np
import pandas as pd
import streamlit as st

import expense_tracker as tracker

COLUMNS = ["date", "description", "category", "amount"]


st.set_page_config(
    page_title="Expense Tracker",
    page_icon="₹",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
      html, body, [class*="css"] { font-family: "Segoe UI", sans-serif; }
      .stApp { background: #f7f8fa; color: #19212b; }
      [data-testid="stAppViewContainer"] .main .block-container {
        max-width: 1280px; padding: 2rem 2.2rem 3rem;
      }
      [data-testid="stSidebar"] { background: #f0f3f7; }
      [data-testid="stSidebar"] [data-testid="stMarkdownContainer"],
      [data-testid="stSidebar"] label,
      [data-testid="stSidebar"] [data-testid="stWidgetLabel"] p {
        color: #243244 !important;
      }
      [data-testid="stSidebar"] [data-baseweb="input"] input,
      [data-testid="stSidebar"] [data-baseweb="select"] > div,
      [data-testid="stSidebar"] [data-baseweb="select"] input {
        color: #15202b !important; background: #ffffff !important;
      }
      .page-heading {
        padding: .25rem 0 1.15rem; border-bottom: 1px solid #e2e7ed;
        margin-bottom: 1.25rem;
      }
      .page-heading h1 {
        color: #152536; font-size: 2rem; letter-spacing: -.035em; margin: 0;
      }
      .page-heading p { color: #526173; font-size: 1rem; margin: .3rem 0 0; }
      div[data-testid="stMetric"] {
        background: #ffffff; border: 1px solid #e0e6ec; border-radius: 12px;
        padding: 1rem 1.1rem; min-height: 102px;
      }
      div[data-testid="stMetricLabel"] { color: #536273 !important; font-weight: 600; }
      div[data-testid="stMetricValue"] { color: #132538 !important; font-weight: 700; }
      div[data-testid="stFormSubmitButton"] button {
        min-height: 2.8rem; border-radius: 9px; font-weight: 700;
      }
      div[data-testid="stDataFrame"] { border: 1px solid #dce3ea; border-radius: 10px; }
      .month-divider {
        display: flex; justify-content: space-between; align-items: center;
        border-top: 3px solid #475569; padding: .65rem .15rem .4rem;
        margin-top: 1.2rem; color: #1e293b; font-weight: 700;
      }
      .month-divider strong { color: #334155; font-variant-numeric: tabular-nums; }
      h2, h3, h4 { color: #1c2d3e; letter-spacing: -.015em; }
    </style>
    """,
    unsafe_allow_html=True,
)


def read_data():
    empty = pd.DataFrame(columns=COLUMNS)
    if not tracker.DATA_FILE.exists():
        return empty
    try:
        expenses = pd.read_csv(tracker.DATA_FILE)
    except (OSError, pd.errors.EmptyDataError, pd.errors.ParserError) as error:
        st.error(f"Could not load expense data: {error}")
        return empty

    required = {"date", "category", "amount"}
    missing = required - set(expenses.columns)
    if missing:
        st.error(
            "Expense file is missing required columns: "
            + ", ".join(sorted(missing))
        )
        return empty
    if "description" not in expenses.columns:
        expenses["description"] = ""

    expenses = expenses[COLUMNS].copy()
    expenses["date"] = pd.to_datetime(expenses["date"], errors="coerce")
    expenses["amount"] = pd.to_numeric(expenses["amount"], errors="coerce")
    expenses["category"] = expenses["category"].astype("string").str.strip()
    expenses["description"] = expenses["description"].fillna("").astype("string").str.strip()
    expenses = expenses.dropna(subset=["date", "category", "amount"])
    expenses = expenses[expenses["amount"] > 0]
    return expenses.reset_index(drop=True)

def save_data(expenses):
    tracker.DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    saved = expenses[COLUMNS].copy()
    saved["date"] = pd.to_datetime(saved["date"]).dt.strftime("%Y-%m-%d")
    saved.to_csv(tracker.DATA_FILE, index=False)


def money(value):
    return f"₹{value:,.2f}"


def set_notice(message):
    st.session_state["expense_notice"] = message


def period_bounds(period, today):
    if period == "This month":
        start = today.replace(day=1)
        end = today
    elif period == "Last month":
        end = today.replace(day=1) - pd.Timedelta(days=1)
        start = end.replace(day=1)
    elif period == "Last 30 days":
        start = today - pd.Timedelta(days=29)
        end = today
    elif period == "This year":
        start = today.replace(month=1, day=1)
        end = today
    else:
        return None, None
    return pd.Timestamp(start), pd.Timestamp(end)


today = pd.Timestamp(date.today())
notice = st.session_state.pop("expense_notice", None)
if notice:
    st.success(notice)

st.markdown(
    """
    <div class="page-heading">
      <h1>Expense tracker</h1>
      <p>Record each purchase, then review the numbers that matter.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

expenses = read_data()
if not expenses.empty:
    expenses["date"] = pd.to_datetime(expenses["date"], errors="coerce")
    expenses = expenses.dropna(subset=["date", "amount", "category"]).reset_index(drop=True)

with st.container(border=True):
    st.subheader("Add an expense")
    with st.form("add_expense_form", clear_on_submit=True):
        entry_cols = st.columns([2.1, 1.25, 1.2, 1.1])
        description = entry_cols[0].text_input(
            "Description (optional)",
            placeholder="e.g. Weekly groceries",
            help="A short name makes this transaction easy to find later.",
        )
        amount = entry_cols[1].number_input(
            "Amount (₹)",
            min_value=0.0,
            value=0.0,
            step=50.0,
            format="%.2f",
        )
        category_options = sorted(
            set(tracker.CATEGORIES)
            | set(expenses["category"].dropna().astype(str).tolist())
        )
        category = entry_cols[2].selectbox("Category", options=category_options)
        expense_date = entry_cols[3].date_input("Date", value=date.today())
        submitted = st.form_submit_button(
            "Save expense",
            type="primary",
            use_container_width=True,
        )

    if submitted:
        if amount <= 0:
            st.error("Enter an amount greater than zero.")
        else:
            new_entry = pd.DataFrame(
                [[pd.Timestamp(expense_date), description.strip(), category, float(amount)]],
                columns=COLUMNS,
            )
            updated_expenses = pd.concat([expenses, new_entry], ignore_index=True)
            try:
                save_data(updated_expenses)
                set_notice(f"Saved {description.strip() or category} for {money(float(amount))}.")
                st.rerun()
            except OSError as error:
                st.error(f"Could not save this expense: {error}")
with st.sidebar:
    st.markdown("## Find expenses")
    period = st.selectbox(
        "Date range",
        ["All time", "This month", "Last month", "Last 30 days", "This year"],
        index=0,
    )
    all_categories = sorted(expenses["category"].dropna().astype(str).unique().tolist())
    selected_categories = st.multiselect(
        "Categories",
        options=all_categories,
        default=all_categories,
        help="Clear the selection to include no categories.",
    )
    query = st.text_input("Search descriptions", placeholder="e.g. groceries")

data = expenses.copy()
if not data.empty:
    data["date"] = pd.to_datetime(data["date"], errors="coerce")
    start_date, end_date = period_bounds(period, today)
    if start_date is not None:
        data = data[data["date"].between(start_date, end_date)]
    data = data[data["category"].astype(str).isin(selected_categories)]
    if query.strip():
        data = data[
            data["description"].astype(str).str.contains(
                query.strip(), case=False, na=False, regex=False
            )
        ]

total = float(data["amount"].sum()) if not data.empty else 0.0
average = float(data["amount"].mean()) if not data.empty else 0.0
largest = float(data["amount"].max()) if not data.empty else 0.0

summary_cols = st.columns(4)
summary_cols[0].metric("Total in selected range", money(total))
summary_cols[1].metric("Transactions", f"{len(data):,}")
summary_cols[2].metric("Average transaction", money(average))
summary_cols[3].metric("Largest transaction", money(largest))

if period == "All time":
    st.caption(f"Showing {len(data):,} matching transactions from your full history.")
else:
    range_start, range_end = period_bounds(period, today)
    st.caption(
        f"{period}: {range_start:%d %b %Y} – {range_end:%d %b %Y} "
        f"· {len(data):,} matching transactions"
    )

st.subheader("Transactions")
if data.empty:
    st.info("No expenses match these filters. Add an expense above or choose a wider date range.")
else:
    table = data.sort_values("date", ascending=False).copy()
    table["amount"] = pd.to_numeric(table["amount"], errors="coerce")
    for month, month_rows in table.groupby(
        table["date"].dt.to_period("M"), sort=False
    ):
        st.markdown(
            f'<div class="month-divider"><span>{month.strftime("%B %Y")}</span>'
            f'<strong>{money(float(month_rows["amount"].sum()))} · '
            f'{len(month_rows)} transactions</strong></div>',
            unsafe_allow_html=True,
        )
        st.dataframe(
            month_rows[COLUMNS],
            use_container_width=True,
            hide_index=True,
            height=min(520, max(150, 44 + 35 * len(month_rows))),
            column_config={
                "date": st.column_config.DateColumn("Date", format="DD MMM YYYY"),
                "description": st.column_config.TextColumn("Description", width="large"),
                "category": st.column_config.TextColumn("Category", width="medium"),
                "amount": st.column_config.NumberColumn(
                    "Amount (₹)", format="₹ %.2f", width="medium"
                ),
            },
        )
    with st.expander("Correct or remove a transaction"):
        row_ids = data.index.tolist()

        def transaction_label(row_id):
            row = expenses.loc[row_id]
            description_text = str(row.get("description", "")).strip() or str(row["category"])
            return (
                f"{row['date']:%d %b %Y} · {description_text} · "
                f"{row['category']} · {money(float(row['amount']))}"
            )

        selected_id = st.selectbox(
            "Choose a transaction",
            options=row_ids,
            format_func=transaction_label,
        )
        selected_row = expenses.loc[selected_id]
        with st.form(f"edit_expense_{selected_id}"):
            edit_cols = st.columns([2, 1.2, 1.2, 1.2])
    
            edited_description = edit_cols[0].text_input(
                "Description",
                value=str(selected_row["description"]),
                key=f"edit_description_{selected_id}",
            )
            edited_amount = edit_cols[1].number_input(
                "Amount (₹)",
                min_value=0.01,
                value=float(selected_row["amount"]),
                step=50.0,
                format="%.2f",
                key=f"edit_amount_{selected_id}",
            )
            edited_category = edit_cols[2].selectbox(
                "Category",
                options=category_options,
                index=category_options.index(str(selected_row["category"])),
                key=f"edit_category_{selected_id}",
            )
            edited_date = edit_cols[3].date_input(
                "Date",
                value=selected_row["date"].date(),
                key=f"edit_date_{selected_id}",
            )
            update = st.form_submit_button("Save correction", type="primary")

        if update:
            expenses.loc[selected_id, COLUMNS] = [
                pd.Timestamp(edited_date),
                edited_description.strip(),
                edited_category,
                float(edited_amount),
            ]
            try:
                save_data(expenses)
                set_notice("Transaction updated.")
                st.rerun()
            except OSError as error:
                st.error(f"Could not update this transaction: {error}")

        confirm_delete = st.checkbox("I want to permanently delete this transaction.", key=f"confirm_delete_{selected_id}")
        if st.button("Delete transaction", disabled=not confirm_delete):
            expenses = expenses.drop(index=selected_id).reset_index(drop=True)
            try:
                save_data(expenses)
                set_notice("Transaction deleted.")
                st.rerun()
            except OSError as error:
                st.error(f"Could not delete this transaction: {error}")

    csv_data = table[COLUMNS].to_csv(index=False).encode("utf-8")
    st.download_button(
        "Download these transactions",
        data=csv_data,
        file_name="expenses.csv",
        mime="text/csv",
    )

if not data.empty:
    st.subheader("Category totals")
    category_summary = (
        data.groupby("category")
        .agg(
            total_spent=("amount", "sum"),
            transactions=("amount", "size"),
        )
        .sort_values("total_spent", ascending=False)
    )
    category_summary["share"] = (
        category_summary["total_spent"] / category_summary["total_spent"].sum() * 100
    )
    category_summary = category_summary.reset_index()
    st.dataframe(
        category_summary,
        use_container_width=True,
        hide_index=True,
        column_config={
            "category": st.column_config.TextColumn("Category"),
            "total_spent": st.column_config.NumberColumn(
                "Total spent (₹)", format="₹ %.2f"
            ),
            "transactions": st.column_config.NumberColumn(
                "Transactions", format="%d"
            ),
            "share": st.column_config.NumberColumn(
                "Share of total", format="%.1f%%"
            ),
        },
    )

if tracker.LinearRegression is not None:
    with st.expander("Monthly estimate"):
        history = expenses.copy()
        if not history.empty:
            history["date"] = pd.to_datetime(history["date"], errors="coerce")
            monthly_totals = history.groupby(
                history["date"].dt.to_period("M")
            )["amount"].sum()
            current_month = today.to_period("M")
            observed = monthly_totals.loc[monthly_totals.index <= current_month]
        else:
            observed = pd.Series(dtype=float)

        if len(observed) < 3:
            st.info("Add expenses in at least 3 different months to see an estimate.")
        else:
            month_numbers = [month.ordinal for month in observed.index]
            values = observed.to_numpy(dtype=float)
            model = tracker.LinearRegression()
            model.fit([[month] for month in month_numbers], np.log1p(values))
            forecast = float(
                np.expm1(model.predict([[(current_month + 1).ordinal]])[0])
            )
            if np.isfinite(forecast) and forecast > 0:
                st.metric("Estimated next-month spending", money(forecast))
            else:
                st.info("A positive estimate is not available from the recorded monthly trend.")

