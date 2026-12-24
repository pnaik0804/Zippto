"""Zippto Night Owl dashboard. Run: streamlit run dashboard.py"""
import pandas as pd
import streamlit as st

from chat import show_chat
from forecast import backtest, daily_night_orders, weekday_average

st.set_page_config(page_title="Zippto Night Owl", layout="wide")


@st.cache_data
def load():
    data = pd.read_parquet("data/dashboard.parquet")
    data["week"] = pd.to_datetime(data.week).dt.date   # plain dates for the week slider
    return data


df = load()
st.title("Zippto Night Owl")
st.caption("Cleaned, delivered orders, 3 Aug to 22 Nov 2026 (IST). Night delivery launched 28 Sep.")

# Filters: an empty box means "all".
for column, label in [("city", "City"), ("hour_band", "Hour band"), ("experiment_group", "Experiment group")]:
    picked = st.sidebar.multiselect(label, sorted(df[column].unique()))
    if picked:
        df = df[df[column].isin(picked)]

weeks = sorted(load().week.unique())
first, last = st.sidebar.select_slider("Weeks (Monday start)", weeks, value=(weeks[8], weeks[-1]))
df = df[(df.week >= first) & (df.week <= last)]

if df.empty:
    st.warning("No orders match these filters.")
    st.stop()


def metrics(data):
    per_user = data.groupby("customer_id").size()
    return {
        "Orders": len(data),
        "GMV (₹)": data.gmv.sum(),
        "AOV (₹)": data.gmv.mean(),
        "Margin per order (₹)": data.margin.mean(),
        "Repeat rate (%)": 100 * (per_user >= 2).mean(),
        "On-time (%)": 100 * data.on_time.mean(),
    }


def table(data, by):
    rows = [{by: key, **metrics(group)} for key, group in data.groupby(by)]
    return pd.DataFrame(rows).set_index(by)


total = metrics(df)
for box, (name, value) in zip(st.columns(6), total.items()):
    box.metric(name, f"{value:,.0f}" if name in ("Orders", "GMV (₹)") else f"{value:,.2f}")
st.caption("Margin is after goods margin, delivery fee, rider, packaging and night store cost; "
           "refunds are not deducted. Repeat rate is the share of customers with 2+ orders "
           "within the current selection.")

st.subheader("Weekly trend")
metric = st.selectbox("Metric", list(total))
split = st.radio("Split by", ["hour_band", "city", "experiment_group"], horizontal=True)
trend = pd.DataFrame({key: table(group, "week")[metric] for key, group in df.groupby(split)})
st.line_chart(trend)

st.subheader("Drill down: city, then store, then orders")
st.dataframe(table(df, "city").round(2))
city = st.selectbox("Open a city", sorted(df.city.unique()))
in_city = df[df.city == city]
st.dataframe(table(in_city, "store_id").round(2))
store = st.selectbox("Open a store", sorted(in_city.store_id.unique()))
orders = in_city[in_city.store_id == store].sort_values("ts_ist", ascending=False)
st.caption(f"Latest 500 of {len(orders):,} orders in {store}")
st.dataframe(orders.head(500)[["order_id", "ts_ist", "gmv", "refund", "margin", "on_time", "experiment_group"]],
             hide_index=True)

st.subheader("Night demand forecast: next 4 weeks")
history = daily_night_orders(load())
forecast = weekday_average(history)
st.line_chart(forecast)
st.dataframe(forecast.resample("7D").sum().round(0))
st.caption("Average of the same weekday over the last 4 weeks. Uses all night orders, so the sidebar filters "
           "do not apply. It assumes the current fee experiment continues. Average error on the last 14 "
           "nights, by city: " + ", ".join(f"{c} {e:.1f}%" for c, e in backtest(history).items()))

show_chat(load())
