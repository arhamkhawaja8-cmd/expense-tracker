"""Expense Tracker - Streamlit UI."""
from datetime import date

import plotly.express as px
import streamlit as st

import database as db

CATEGORIES = ["Food", "Transport", "Bills", "Shopping", "Health", "Entertainment", "Other"]

st.set_page_config(page_title="Expense Tracker", page_icon="💰", layout="wide")
db.init_db()

st.title("💰 Expense Tracker")

# ---------- Sidebar: add expense ----------
with st.sidebar:
    st.header("Add Expense")
    with st.form("add_form", clear_on_submit=True):
        exp_date = st.date_input("Date", value=date.today())
        category = st.selectbox("Category", CATEGORIES)
        description = st.text_input("Description")
        amount = st.number_input("Amount", min_value=0.0, step=1.0, format="%.2f")
        submitted = st.form_submit_button("Add", width="stretch")

    if submitted:
        if amount <= 0:
            st.error("Amount must be greater than 0.")
        else:
            db.add_expense(exp_date.isoformat(), category, description.strip(), amount)
            st.success("Expense added!")

df = db.get_expenses()

if df.empty:
    st.info("No expenses yet. Add your first one from the sidebar.")
    st.stop()

# ---------- Filters ----------
col_a, col_b = st.columns(2)
selected_cats = col_a.multiselect("Filter by category", CATEGORIES, default=CATEGORIES)
min_d, max_d = df["date"].min().date(), df["date"].max().date()
date_range = col_b.date_input("Date range", value=(min_d, max_d), min_value=min_d, max_value=max_d)

filtered = df[df["category"].isin(selected_cats)]
if isinstance(date_range, tuple) and len(date_range) == 2:
    start, end = date_range
    filtered = filtered[(filtered["date"].dt.date >= start) & (filtered["date"].dt.date <= end)]

# ---------- Metrics ----------
m1, m2, m3 = st.columns(3)
m1.metric("Total Spent", f"{filtered['amount'].sum():,.2f}")
m2.metric("Transactions", len(filtered))
m3.metric("Average / Transaction", f"{filtered['amount'].mean():,.2f}" if len(filtered) else "0.00")

# ---------- Charts ----------
if not filtered.empty:
    c1, c2 = st.columns(2)
    by_cat = filtered.groupby("category", as_index=False)["amount"].sum()
    c1.plotly_chart(
        px.pie(by_cat, names="category", values="amount", title="Spending by Category", hole=0.4),
        width="stretch",
    )
    by_month = (
        filtered.assign(month=filtered["date"].dt.to_period("M").astype(str))
        .groupby("month", as_index=False)["amount"].sum()
    )
    c2.plotly_chart(
        px.bar(by_month, x="month", y="amount", title="Monthly Spending"),
        width="stretch",
    )

# ---------- Table ----------
st.subheader("Expenses")
show = filtered.copy()
show["date"] = show["date"].dt.strftime("%Y-%m-%d")
st.dataframe(show, width="stretch", hide_index=True)

st.download_button(
    "⬇️ Download CSV",
    data=show.to_csv(index=False).encode("utf-8"),
    file_name="expenses.csv",
    mime="text/csv",
)

# ---------- Delete ----------
with st.expander("Delete an expense"):
    del_id = st.selectbox(
        "Select expense",
        options=filtered["id"].tolist(),
        format_func=lambda i: (
            f"#{i} | {filtered.loc[filtered['id'] == i, 'category'].iloc[0]} | "
            f"{filtered.loc[filtered['id'] == i, 'amount'].iloc[0]:.2f}"
        ),
    )
    if st.button("Delete", type="primary"):
        db.delete_expense(int(del_id))
        st.rerun()