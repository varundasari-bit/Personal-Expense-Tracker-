"""Streamlit expense tracker focused on clear entry and a useful transaction ledger."""

from datetime import date

import numpy as np
import pandas as pd
import streamlit as st

import expense_tracker as tracker

try:
    from sklearn.linear_model import LogisticRegression
except ImportError:
    LogisticRegression = None

COLUMNS = ["date", "description", "category", "amount"]
SAVINGS_COLUMNS = ["date", "description", "action", "amount"]
SAVINGS_FILE = tracker.DATA_FILE.with_name("savings.csv")


st.set_page_config(
    page_title="Expense Tracker",
    page_icon="₹",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
      :root {
        --coral: #D96B5B;
        --aqua: #63B7B0;
        --butter-yellow: #FFF1B8;
        --beige: #F1E6D2;
        --olive-green: #596B3F;
        --mustard-yellow: #B8871B;
        --dusty-pink: #D89AA6;
        --ink: #1F2933;
      }
      html, body, [class*="css"] { font-family: "Segoe UI", sans-serif; }
      .stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"] {
        background: var(--beige) !important; color: #111111 !important;
      }
      .stApp p, .stApp label, .stApp h1, .stApp h2, .stApp h3,
      .stApp h4, .stApp li, .stApp small,
      [data-testid="stMarkdownContainer"], [data-testid="stMarkdownContainer"] *,
      [data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] *,
      [data-testid="stWidgetLabel"], [data-testid="stWidgetLabel"] *,
      [data-testid="stAlert"], [data-testid="stAlert"] * {
        color: #111111 !important;
      }
      [data-testid="stTextInput"] input,
      [data-testid="stNumberInput"] input,
      [data-testid="stDateInput"] input,
      [data-baseweb="select"] * {
        color: #000000 !important; background-color: #FFFCF5 !important;
      }
      [data-testid="stNumberInput"] button,
      [data-testid="stDateInput"] button {
        color: #000000 !important; background-color: #FFF9E8 !important;
        border-color: #1F2933 !important;
      }
      [data-testid="stNumberInput"] button svg,
      [data-testid="stDateInput"] button svg { fill: #000000 !important; }
      input::placeholder, textarea::placeholder { color: #454545 !important; opacity: 1 !important; }
      [data-testid="stAppViewContainer"] .main .block-container {
        max-width: 1280px; padding: 2rem 2.2rem 3rem;
      }
      [data-testid="stSidebar"] { background: var(--butter-yellow); }
      [data-testid="stSidebar"] [data-testid="stMarkdownContainer"],
      [data-testid="stSidebar"] label,
      [data-testid="stSidebar"] [data-testid="stWidgetLabel"] p {
        color: #111111 !important;
      }
      [data-testid="stSidebar"] [data-baseweb="input"] input,
      [data-testid="stSidebar"] [data-baseweb="select"] > div,
      [data-testid="stSidebar"] [data-baseweb="select"] input {
        color: #000000 !important; background: #FFFCF5 !important;
      }
      .page-heading {
        padding: .25rem 0 1.15rem; border-bottom: 2px solid var(--dusty-pink);
        margin-bottom: 1.25rem;
      }
      .page-heading h1 {
        color: var(--ink); font-size: 2rem; letter-spacing: -.035em; margin: 0;
      }
      .page-heading p { color: #58636b; font-size: 1rem; margin: .3rem 0 0; }
      div[data-testid="stMetric"] {
        background: #FFFCF5; border: 1px solid #D8CBB4; border-radius: 12px;
        padding: 1rem 1.1rem; min-height: 102px;
      }
      div[data-testid="stMetricLabel"] { color: #58636b !important; font-weight: 600; }
      div[data-testid="stMetricValue"] { color: var(--ink) !important; font-weight: 700; }
      [data-testid^="stBaseButton-"],
      div[data-testid="stFormSubmitButton"] button,
      button {
        background: #ffffff !important;
        border: 1px solid #111111 !important;
        color: #000000 !important;
        opacity: 1 !important;
      }
      [data-testid^="stBaseButton-"],
      div[data-testid="stFormSubmitButton"] button {
        min-height: 2.8rem; border-radius: 9px; font-weight: 700;
      }
      [data-testid="stNumberInput"] button,
      [data-testid="stDateInput"] button {
        min-height: 1.5rem; border-radius: 6px; padding: 0 .35rem;
      }
      [data-testid^="stBaseButton-"] *,
      div[data-testid="stFormSubmitButton"] button *,
      [data-testid="stNumberInput"] button *,
      [data-testid="stDateInput"] button *, button * {
        color: #000000 !important; fill: #000000 !important;
      }
      [data-testid^="stBaseButton-"]:hover,
      div[data-testid="stFormSubmitButton"] button:hover,
      [data-testid="stNumberInput"] button:hover,
      [data-testid="stDateInput"] button:hover, button:hover {
        background: #ffffff !important; border-color: #000000 !important;
      }
      [data-testid^="stBaseButton-"]:focus-visible,
      div[data-testid="stFormSubmitButton"] button:focus-visible,
      [data-testid="stNumberInput"] button:focus-visible,
      [data-testid="stDateInput"] button:focus-visible, button:focus-visible {
        outline: 3px solid var(--mustard-yellow) !important;
        outline-offset: 2px !important;
      }
      [data-testid="stTextInput"] input,
      [data-testid="stNumberInput"] input { border-radius: 8px; }
      div[data-testid="stDataFrame"] { border: 1px solid #D8CBB4; border-radius: 10px; }
      .month-divider {
        display: flex; justify-content: space-between; align-items: center;
        border-top: 3px solid var(--coral); padding: .65rem .15rem .4rem;
        margin-top: 1.2rem; color: var(--ink); font-weight: 700;
      }
      .month-divider strong { color: var(--olive-green); font-variant-numeric: tabular-nums; }
      h2, h3, h4 { color: var(--ink); letter-spacing: -.015em; }
      [data-testid="stAlert"][kind="success"] { background: #E2F2ED; border-color: var(--aqua); }
      [data-testid="stAlert"][kind="warning"] { background: var(--butter-yellow); border-color: var(--mustard-yellow); }
      [data-testid="stAlert"][kind="error"] { background: #FBE8E8; border-color: var(--dusty-pink); }
      .month-divider strong { font-variant-numeric: tabular-nums; }
      @media (max-width: 760px) {
        [data-testid="stAppViewContainer"] .main .block-container { padding: 1rem .8rem 2rem; }
        .month-divider { align-items: flex-start; flex-direction: column; gap: .2rem; }
      }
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


def read_savings():
    if not SAVINGS_FILE.exists():
        return pd.DataFrame(columns=SAVINGS_COLUMNS)
    try:
        savings = pd.read_csv(SAVINGS_FILE)
    except (OSError, pd.errors.EmptyDataError, pd.errors.ParserError) as error:
        st.error(f"Could not load savings history: {error}")
        return pd.DataFrame(columns=SAVINGS_COLUMNS)
    if not set(SAVINGS_COLUMNS).issubset(savings.columns):
        st.error("Savings history has an unexpected format and could not be loaded.")
        return pd.DataFrame(columns=SAVINGS_COLUMNS)
    savings = savings[SAVINGS_COLUMNS].copy()
    savings["date"] = pd.to_datetime(savings["date"], errors="coerce")
    savings["amount"] = pd.to_numeric(savings["amount"], errors="coerce")
    savings["description"] = savings["description"].fillna("").astype(str)
    savings["action"] = savings["action"].astype(str)
    savings = savings.dropna(subset=["date", "amount"])
    return savings[savings["amount"] > 0].reset_index(drop=True)


def save_savings(savings):
    SAVINGS_FILE.parent.mkdir(parents=True, exist_ok=True)
    saved = savings[SAVINGS_COLUMNS].copy()
    saved["date"] = pd.to_datetime(saved["date"]).dt.strftime("%Y-%m-%d")
    saved.to_csv(SAVINGS_FILE, index=False)


@st.cache_resource
def purchase_affordability_model():
    if LogisticRegression is None:
        return None
    ratios = np.linspace(0.0, 2.0, 401).reshape(-1, 1)
    affordable_labels = (ratios[:, 0] <= 1.0).astype(int)
    model = LogisticRegression(C=10000, random_state=0)
    model.fit(ratios, affordable_labels)
    return model


def predict_purchase_affordability(balance, price, reserve):
    available_after_reserve = max(float(balance) - float(reserve), 0.0)
    if available_after_reserve <= 0:
        return False
    model = purchase_affordability_model()
    if model is None:
        return float(price) <= available_after_reserve
    cost_ratio = float(price) / available_after_reserve
    return bool(model.predict(np.array([[cost_ratio]]))[0])


def money(value):
    amount = f"{abs(float(value)):.2f}"
    whole, decimals = amount.split(".")
    if len(whole) > 3:
        last_three = whole[-3:]
        remaining = whole[:-3]
        groups = []
        while remaining:
            groups.insert(0, remaining[-2:])
            remaining = remaining[:-2]
        whole = ",".join(groups + [last_three])
    sign = "-" if float(value) < 0 else ""
    return f"{sign}₹{whole}.{decimals}"

def set_notice(message):
    st.session_state["expense_notice"] = message


def period_bounds(period, today):
    if period == "This month":
        start = today.replace(day=1)
        end = today
    elif period == "Last month":
        end = today.replace(day=1) - pd.Timedelta(days=1)
        start = end.replace(day=1)
    elif period == "Past 30 days":
        start = today - pd.Timedelta(days=29)
        end = today
    elif period == "This year":
        start = today.replace(month=1, day=1)
        end = today
    else:
        return None, None
    return pd.Timestamp(start), pd.Timestamp(end)





def render_savings():
    savings = read_savings()
    savings_balance = float(
        savings.loc[savings["action"] == "Added", "amount"].sum()
        - savings.loc[savings["action"] == "Spent", "amount"].sum()
    )

    with st.container(border=True):
        st.subheader("Savings")
        st.caption("Track money set aside and check a planned purchase before you spend.")
        savings_cols = st.columns([1, 1, 1.25], gap="large")
        savings_cols[0].metric("Available savings", money(savings_balance))
        savings_cols[1].metric(
            "Added to savings", money(float(savings.loc[savings["action"] == "Added", "amount"].sum()))
        )
        savings_cols[2].metric(
            "Spent from savings", money(float(savings.loc[savings["action"] == "Spent", "amount"].sum()))
        )

        add_col, plan_col = st.columns(2, gap="large")
        with add_col:
            st.markdown("#### Add money to savings")
            with st.form("add_savings_form", clear_on_submit=True):
                savings_add_amount = st.number_input(
                    "Amount to add (₹)", min_value=0.0, value=0.0, step=500.0,
                    format="%.2f", key="savings_add_amount",
                )
                savings_add_note = st.text_input(
                    "Note (optional)", placeholder="e.g. Monthly savings",
                    key="savings_add_note",
                )
                add_savings = st.form_submit_button(
                    "Add to savings", type="primary", use_container_width=True
                )
            if add_savings:
                if savings_add_amount <= 0:
                    st.error("Enter an amount greater than zero.")
                else:
                    savings.loc[len(savings)] = [
                        pd.Timestamp(date.today()), savings_add_note.strip() or "Savings deposit",
                        "Added", float(savings_add_amount),
                    ]
                    try:
                        save_savings(savings)
                        set_notice(f"Added {money(savings_add_amount)} to savings.")
                        st.rerun()
                    except OSError as error:
                        st.error(f"Could not update savings: {error}")

        with plan_col:
            st.markdown("#### Can I afford this?")
            planned_item = st.text_input(
                "What are you thinking of buying?",
                placeholder="e.g. Headphones",
                key="planned_savings_item",
            )
            planned_amount = st.number_input(
                "Planned cost (₹)", min_value=0.0, value=0.0, step=100.0,
                format="%.2f", key="planned_savings_amount",
            )
            reserve = st.number_input(
                "Minimum savings to keep (₹)", min_value=0.0, value=0.0, step=500.0,
                format="%.2f", help="Set the basic amount you want to keep untouched.",
                key="savings_reserve",
            )
            remaining_after_purchase = savings_balance - float(planned_amount)
            if planned_amount > 0:
                st.metric("Savings left after purchase", money(remaining_after_purchase))
                should_buy = predict_purchase_affordability(
                    savings_balance, planned_amount, reserve
                )
                if should_buy:
                    st.success("Recommendation: Buy")
                elif remaining_after_purchase < 0:
                    st.error("Recommendation: Don't buy")
                else:
                    st.warning("Recommendation: Don't buy")
            record_purchase = st.button(
                "Record purchase from savings",
                disabled=planned_amount <= 0 or planned_amount > savings_balance,
                key="record_savings_purchase",
                help="Records the purchase and subtracts it from your savings balance.",
            )
            if record_purchase:
                savings.loc[len(savings)] = [
                    pd.Timestamp(date.today()), planned_item.strip() or "Purchase",
                    "Spent", float(planned_amount),
                ]
                try:
                    save_savings(savings)
                    set_notice(f"Recorded {money(planned_amount)} spent from savings.")
                    st.rerun()
                except OSError as error:
                    st.error(f"Could not update savings: {error}")

        if not savings.empty:
            with st.expander("Savings activity"):
                activity = savings.sort_values("date", ascending=False).copy()
                activity["amount"] = activity.apply(
                    lambda row: -row["amount"] if row["action"] == "Spent" else row["amount"],
                    axis=1,
                )
                st.dataframe(
                    activity[["date", "description", "action", "amount"]],
                    use_container_width=True,
                    hide_index=True,
                    column_config={
                        "date": st.column_config.DateColumn("Date", format="DD MMM YYYY"),
                        "description": st.column_config.TextColumn("Details", width="large"),
                        "action": st.column_config.TextColumn("Type"),
                        "amount": st.column_config.NumberColumn("Change (₹)", format="₹ %.2f"),
                    },
                )


today = pd.Timestamp(date.today())
notice = st.session_state.pop("expense_notice", None)
if notice:
    st.success(notice)

with st.sidebar:
    section = st.radio("Go to section", ["Expenses", "Savings"], key="main_section")

page_title = "My expenses" if section == "Expenses" else "Savings"
page_subtitle = (
    "Add an expense and see where your money is going."
    if section == "Expenses"
    else "Track what you set aside and plan purchases around your savings."
)

st.markdown(
    f"""
    <div class="page-heading">
      <h1>{page_title}</h1>
      <p>{page_subtitle}</p>
    </div>
    """,
    unsafe_allow_html=True,
)

if section == "Savings":
    render_savings()
    st.stop()

expenses = read_data()
if not expenses.empty:
    expenses["date"] = pd.to_datetime(expenses["date"], errors="coerce")
    expenses = expenses.dropna(subset=["date", "amount", "category"]).reset_index(drop=True)

with st.container(border=True):
    st.subheader("Add an expense")
    st.caption("Enter the amount and date. The description is optional.")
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
    st.markdown("## Filter and search")
    period = st.selectbox(
        "Show expenses for",
        ["Any date", "This month", "Last month", "Past 30 days", "This year"],
        index=0,
    )
    all_categories = sorted(expenses["category"].dropna().astype(str).unique().tolist())
    selected_categories = st.multiselect(
        "Expense categories",
        options=all_categories,
        default=all_categories,
        help="Choose categories to narrow the list.",
    )
    query = st.text_input(
        "Search expenses",
        placeholder="Try groceries, lunch, or Transport",
        help="Search across both the description and category.",
    )

data = expenses.copy()
if not data.empty:
    data["date"] = pd.to_datetime(data["date"], errors="coerce")
    start_date, end_date = period_bounds(period, today)
    if start_date is not None:
        data = data[data["date"].between(start_date, end_date)]
    data = data[data["category"].astype(str).isin(selected_categories)]
    if query.strip():
        details_match = data["description"].astype(str).str.contains(
            query.strip(), case=False, na=False, regex=False
        )
        category_match = data["category"].astype(str).str.contains(
            query.strip(), case=False, na=False, regex=False
        )
        data = data[details_match | category_match]

total = float(data["amount"].sum()) if not data.empty else 0.0
average = float(data["amount"].mean()) if not data.empty else 0.0
largest = float(data["amount"].max()) if not data.empty else 0.0

summary_cols = st.columns(4)
summary_cols[0].metric("Total spent", money(total))
summary_cols[1].metric("Number of expenses", f"{len(data):,}")
summary_cols[2].metric("Average expense", money(average))
summary_cols[3].metric("Largest expense", money(largest))
st.caption("Totals reflect the date, category, and search filters you selected.")

if period == "Any date":
    st.caption(f"Showing {len(data):,} expenses from your full history.")
else:
    range_start, range_end = period_bounds(period, today)
    st.caption(
        f"{period}: {range_start:%d %b %Y} – {range_end:%d %b %Y} "
        f"· {len(data):,} expenses"
    )

st.subheader("Your expenses")
if data.empty:
    st.info("No expenses found. Try a different date range or search, or add an expense above.")
else:
    table = data.sort_values("date", ascending=False).copy()
    table["amount"] = pd.to_numeric(table["amount"], errors="coerce")
    for month, month_rows in table.groupby(
        table["date"].dt.to_period("M"), sort=False
    ):
        st.markdown(
            f'<div class="month-divider"><span>{month.strftime("%B %Y")}</span>'
            f'<strong>{money(float(month_rows["amount"].sum()))} · '
            f'{len(month_rows)} expenses</strong></div>',
            unsafe_allow_html=True,
        )
        display_rows = month_rows[COLUMNS].copy()
        details = display_rows["description"].fillna("").astype(str).str.strip()
        display_rows["description"] = details.mask(details.eq(""), "No description")
        st.dataframe(
            display_rows[COLUMNS],
            use_container_width=True,
            hide_index=True,
            height=min(520, max(190, 44 + 35 * len(month_rows))),
            column_config={
                "date": st.column_config.DateColumn("Date", format="DD MMM YYYY"),
                "description": st.column_config.TextColumn("Details", width="large"),
                "category": st.column_config.TextColumn("Category", width="medium"),
                "amount": st.column_config.NumberColumn(
                    "Amount (₹)", format="₹ %.2f", width="medium"
                ),
            },
        )
    with st.expander("Edit or delete an expense"):
        row_ids = data.index.tolist()

        def transaction_label(row_id):
            row = expenses.loc[row_id]
            description_text = str(row.get("description", "")).strip() or str(row["category"])
            return (
                f"{row['date']:%d %b %Y} · {description_text} · "
                f"{row['category']} · {money(float(row['amount']))}"
            )

        selected_id = st.selectbox(
            "Choose an expense",
            options=row_ids,
            format_func=transaction_label,
        )
        selected_row = expenses.loc[selected_id]
        with st.form(f"edit_expense_{selected_id}"):
            edit_cols = st.columns([2, 1.2, 1.2, 1.2])
    
            edited_description = edit_cols[0].text_input(
                "Details (optional)",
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
            update = st.form_submit_button("Save changes", type="primary")

        if update:
            expenses.loc[selected_id, COLUMNS] = [
                pd.Timestamp(edited_date),
                edited_description.strip(),
                edited_category,
                float(edited_amount),
            ]
            try:
                save_data(expenses)
                set_notice("Expense updated.")
                st.rerun()
            except OSError as error:
                st.error(f"Could not save the changes: {error}")

        confirm_delete = st.checkbox("I understand this will permanently delete the expense.", key=f"confirm_delete_{selected_id}")
        if st.button("Delete expense", disabled=not confirm_delete):
            expenses = expenses.drop(index=selected_id).reset_index(drop=True)
            try:
                save_data(expenses)
                set_notice("Expense deleted.")
                st.rerun()
            except OSError as error:
                st.error(f"Could not delete this expense: {error}")

    csv_data = table[COLUMNS].to_csv(index=False).encode("utf-8")
    st.download_button(
        "Download this list as CSV",
        data=csv_data,
        file_name="expenses.csv",
        mime="text/csv",
    )

if not data.empty:
    st.subheader("Spending by category")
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
    chart_col, detail_col = st.columns([1, 1.4], gap="large")
    with chart_col:
        st.caption("Total spent by category")
        st.bar_chart(
            category_summary.set_index("category")["total_spent"],
            horizontal=True,
            color="#63B7B0",
            y_label="",
            x_label="Amount (₹)",
            use_container_width=True,
        )
    with detail_col:
        st.caption("Category breakdown")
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
                    "Number of expenses", format="%d"
                ),
                "share": st.column_config.NumberColumn(
                    "Share of spending", format="%.1f%%"
                ),
            },
        )

if tracker.LinearRegression is not None:
    with st.expander("Next month estimate"):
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
            st.info("Add expenses across at least 3 different months to see an estimate.")
        else:
            month_numbers = [month.ordinal for month in observed.index]
            values = observed.to_numpy(dtype=float)
            model = tracker.LinearRegression()
            model.fit([[month] for month in month_numbers], np.log1p(values))
            forecast = float(
                np.expm1(model.predict([[(current_month + 1).ordinal]])[0])
            )
            if np.isfinite(forecast) and forecast > 0:
                st.metric("Estimated spending", money(forecast))
            else:
                st.info("There is not enough of a clear spending pattern for an estimate yet.")

