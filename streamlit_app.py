"""Streamlit dashboard for the personal expense tracker."""

from datetime import date
from pathlib import Path

import pandas as pd
import streamlit as st

import expense_tracker as tracker

st.set_page_config(
    page_title="Expense Tracker",
    page_icon="💸",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
      @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@600;700;800&display=swap');
      html, body, [class*="css"] { font-family: 'DM Sans', sans-serif; }
      .stApp { background: #f3f6fb; color: #172033; }
      [data-testid="stAppViewContainer"] .main .block-container {
        max-width: 1440px; padding-top: 2rem; padding-bottom: 3rem;
      }
      [data-testid="stSidebar"] { background: #111827; }
      [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] { color: #f8fafc; }
      [data-testid="stSidebar"] label,
      [data-testid="stSidebar"] [data-testid="stWidgetLabel"] p {
        color: #e2e8f0 !important; font-weight: 600;
      }
      [data-testid="stSidebar"] [data-baseweb="input"] input,
      [data-testid="stSidebar"] [data-baseweb="select"] > div,
      [data-testid="stSidebar"] [data-baseweb="select"] input {
        color: #111827 !important; background: #ffffff !important;
      }
      [data-testid="stSidebar"] [data-baseweb="tag"] {
        background: #dbeafe; color: #1e3a8a;
      }
      [data-testid="stSidebar"] [data-testid="stCaptionContainer"] {
        color: #cbd5e1 !important;
      }
      .hero {
        padding: 2rem 2.2rem; border-radius: 22px; color: #ffffff;
        background: linear-gradient(115deg, #172554 0%, #1d4ed8 58%, #0284c7 115%);
        margin-bottom: 1.6rem; box-shadow: 0 12px 28px #1e3a8a24;
      }
      .hero h1 { font-family: 'Manrope', sans-serif; font-size: 2.35rem; margin: 0; }
      .hero p { color: #e0f2fe; margin: .5rem 0 0; font-size: 1.05rem; }
      div[data-testid="stMetric"] {
        background: #ffffff; border: 1px solid #dce4ef; padding: 1.1rem 1.25rem;
        border-radius: 16px; box-shadow: 0 4px 14px #0f172a0d; min-height: 112px;
      }
      div[data-testid="stMetricLabel"] { color: #475569 !important; font-weight: 600; }
      div[data-testid="stMetricValue"] { color: #0f172a !important; font-weight: 700; }
      .section-title { font-family: 'Manrope', sans-serif; color: #172554; margin: .6rem 0; }
      .forecast {
        background: #ecfdf5; border: 1px solid #6ee7b7; border-left: 5px solid #059669;
        border-radius: 14px; color: #064e3b; padding: 1.1rem 1.3rem; margin: .6rem 0 1rem;
        font-size: 1.05rem;
      }
      div.stButton > button, div[data-testid="stFormSubmitButton"] button {
        border-radius: 10px; font-weight: 700; min-height: 2.8rem;
      }
      div[data-testid="stDataFrame"] { border: 1px solid #dce4ef; border-radius: 12px; }
      h3, h4 { color: #172554; }
    </style>
    """,
    unsafe_allow_html=True,
)


def read_data():
    try:
        return tracker.load_expenses()
    except (OSError, ValueError) as error:
        st.error(f"Could not load expense data: {error}")
        return pd.DataFrame(columns=tracker.COLUMNS)


def save_data(expenses):
    tracker.DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    saved = expenses.copy()
    saved["date"] = pd.to_datetime(saved["date"]).dt.strftime("%Y-%m-%d")
    saved.to_csv(tracker.DATA_FILE, index=False)


def money(value):
    return f"{value:,.2f}"


st.markdown(
    """
    <div class="hero">
      <h1>💸 Expense Tracker</h1>
      <p>A clear view of where your money goes, month by month.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

expenses = read_data()

with st.sidebar:
    st.markdown("## Add an expense")
    st.caption("Record a purchase to include it in your analysis.")
    with st.form("add_expense_form", clear_on_submit=True):
        expense_date = st.date_input("Date", value=date.today())
        category = st.selectbox(
            "Category",
            options=list(tracker.CATEGORIES),
        )
        amount = st.number_input(
            "Amount",
            min_value=0.01,
            value=100.00,
            step=50.00,
            format="%.2f",
        )
        submitted = st.form_submit_button(
            "Add expense",
            type="primary",
            use_container_width=True,
        )

    if submitted:
        new_row = pd.DataFrame(
            [[pd.Timestamp(expense_date), str(category).strip().title(), float(amount)]],
            columns=tracker.COLUMNS,
        )
        expenses = pd.concat([expenses, new_row], ignore_index=True)
        try:
            save_data(expenses)
            st.success("Expense saved.")
            st.rerun()
        except OSError as error:
            st.error(f"Could not save expense: {error}")

    st.divider()
    st.markdown("### View")
    selected_categories = st.multiselect(
        "Filter categories",
        options=sorted(expenses["category"].dropna().unique().tolist())
        if not expenses.empty
        else [],
        default=sorted(expenses["category"].dropna().unique().tolist())
        if not expenses.empty
        else [],
    )
    st.caption(f"Data file: {tracker.DATA_FILE.name}")

if expenses.empty:
    st.info("No expenses yet. Add your first expense from the sidebar to get started.")
    st.stop()

data = expenses.copy()
data["date"] = pd.to_datetime(data["date"])
data["month"] = data["date"].dt.to_period("M")

filtered = data[data["category"].isin(selected_categories)].copy()
if filtered.empty:
    st.warning("No expenses match the selected categories.")
    st.stop()

total = filtered["amount"].sum()
average = filtered["amount"].mean()
top_category = filtered.groupby("category")["amount"].sum().idxmax()
month_count = filtered["month"].nunique()

metric_columns = st.columns(4)
metric_columns[0].metric("Total spending", money(total))
metric_columns[1].metric("Average expense", money(average))
metric_columns[2].metric("Top category", top_category)
metric_columns[3].metric("Months recorded", str(month_count))

st.markdown('<h3 class="section-title">Spending overview</h3>', unsafe_allow_html=True)
chart_left, chart_right = st.columns(2, gap="large")

category_totals = (
    filtered.groupby("category")["amount"].sum().sort_values(ascending=False)
)
monthly_totals = (
    filtered.groupby("month")["amount"].sum().sort_index()
)
monthly_chart = monthly_totals.copy()
monthly_chart.index = monthly_chart.index.astype(str)

with chart_left:
    st.markdown("#### By category")
    st.bar_chart(category_totals, color="#2563eb", height=320)
with chart_right:
    st.markdown("#### Monthly trend")
    st.line_chart(monthly_chart, color="#f97316", height=320)

# A simple trend baseline works best when the selected history covers several months.
if tracker.LinearRegression is not None and len(monthly_totals) >= 3:
    month_values = monthly_totals.to_numpy(dtype=float)
    model = tracker.LinearRegression()
    model.fit([[index] for index in range(len(month_values))], month_values)
    forecast = max(0.0, float(model.predict([[len(month_values)]])[0]))
    st.markdown(
        f"""
        <div class="forecast">
          <strong>Next month estimate: {money(forecast)}</strong><br>
          <span>Linear Regression trend from {len(month_values)} months of recorded spending.</span>
        </div>
        """,
        unsafe_allow_html=True,
    )
elif tracker.LinearRegression is None:
    st.warning("Install scikit-learn to enable the monthly spending forecast.")
else:
    st.info("Record expenses across at least three months to see a monthly forecast.")

with st.expander("Explore your expenses", expanded=False):
    st.caption(
        f"{len(filtered)} entries · "
        f"{filtered['date'].min():%d %b %Y} – {filtered['date'].max():%d %b %Y}"
    )
    display = filtered.sort_values("date", ascending=False).copy()
    display["date"] = display["date"].dt.strftime("%Y-%m-%d")
    st.dataframe(display[tracker.COLUMNS], use_container_width=True, hide_index=True)

    csv_bytes = display[tracker.COLUMNS].to_csv(index=False).encode("utf-8")
    st.download_button(
        "Download filtered CSV",
        data=csv_bytes,
        file_name="expenses.csv",
        mime="text/csv",
    )


