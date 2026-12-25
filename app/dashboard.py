"""Sales dashboard. Reads only dbt marts, so every number is defined in dbt."""

import os

import altair as alt
import pandas as pd
import psycopg2
import streamlit as st
from dotenv import load_dotenv
from psycopg2 import sql

load_dotenv()

SCHEMA = os.environ.get("MARTS_SCHEMA", "public_marts")
SERIES = "#338ced"
REJECT_LABELS = {
    "cancellation": "Cancelled invoice",
    "missing_customer": "No customer ID",
    "non_product_code": "Not a product (postage, fees, manual)",
    "invalid_quantity": "Zero or negative quantity",
    "invalid_price": "Negative price",
}


@st.cache_data(ttl=600, show_spinner="Loading data")
def load(table: str) -> pd.DataFrame:
    conn = psycopg2.connect(
        host=os.environ["POSTGRES_HOST"],
        port=os.environ["POSTGRES_PORT"],
        dbname=os.environ["POSTGRES_DB"],
        user=os.environ["POSTGRES_USER"],
        password=os.environ["POSTGRES_PASSWORD"],
    )
    try:
        with conn.cursor() as cur:
            cur.execute(sql.SQL("select * from {}").format(sql.Identifier(SCHEMA, table)))
            df = pd.DataFrame(cur.fetchall(), columns=[c.name for c in cur.description])
    finally:
        conn.close()
    for column in df.columns:
        if column.endswith(("revenue", "value", "pct", "customer", "orders")):
            df[column] = df[column].astype(float)
    return df


def bar_chart(df: pd.DataFrame, value: str, label: str, title: str) -> alt.Chart:
    return (
        alt.Chart(df)
        .mark_bar(color=SERIES, cornerRadiusEnd=4, height={"band": 0.7})
        .encode(
            x=alt.X(f"{value}:Q", title=title, axis=alt.Axis(format="~s", tickCount=5)),
            y=alt.Y(f"{label}:N", title=None, sort="-x", axis=alt.Axis(labelLimit=260)),
            tooltip=[
                alt.Tooltip(f"{label}:N", title="Name"),
                alt.Tooltip(f"{value}:Q", title=title, format=",.0f"),
            ],
        )
        .properties(height=alt.Step(30))
    )


def overview() -> None:
    monthly = load("monthly_sales_performance").sort_values("month_key")
    years = ["All years", *sorted(monthly["year"].unique(), reverse=True)]
    year = st.selectbox("Year", years, width=200)
    if year != "All years":
        monthly = monthly[monthly["year"] == year]

    revenue, orders = monthly["monthly_revenue"].sum(), monthly["order_count"].sum()
    returned = monthly["returned_revenue"].sum()
    cards = st.columns(4)
    cards[0].metric("Revenue", f"£{revenue:,.0f}")
    cards[1].metric("Net revenue", f"£{monthly['net_revenue'].sum():,.0f}")
    cards[2].metric("Returned", f"{returned / revenue:.1%}", help="Returned value / revenue")
    cards[3].metric("Average order value", f"£{revenue / orders:,.0f}", help=f"{orders:,} orders")

    measures = {
        "Revenue (£)": "monthly_revenue",
        "Net revenue (£)": "net_revenue",
        "Orders": "order_count",
        "Customers": "customer_count",
        "Average order value (£)": "avg_order_value",
    }
    title = st.segmented_control("Monthly trend", list(measures), default="Revenue (£)", required=True)
    trend = monthly.assign(month_key=pd.to_datetime(monthly["month_key"]))
    st.altair_chart(
        alt.Chart(trend)
        .mark_line(color=SERIES, strokeWidth=2, point=alt.OverlayMarkDef(size=64, color=SERIES))
        .encode(
            x=alt.X("yearmonth(month_key):T", title=None, axis=alt.Axis(format="%b %Y", labelOverlap=True)),
            y=alt.Y(f"{measures[title]}:Q", title=title, axis=alt.Axis(format="~s", tickCount=5)),
            tooltip=[
                alt.Tooltip("month_label:N", title="Month"),
                alt.Tooltip(f"{measures[title]}:Q", title=title, format=",.0f"),
            ],
        )
        .properties(height=340)
    )
    partial = monthly.loc[monthly["is_partial_month"], "month_label"]
    if not partial.empty:
        st.caption(f"{partial.iloc[0]} is incomplete, so its totals are lower than a full month.")


def customers() -> None:
    segments = load("customer_segment_metrics").sort_values("net_revenue", ascending=False)
    st.subheader("RFM segments")
    left, right = st.columns([3, 2])
    left.altair_chart(bar_chart(segments, "net_revenue", "rfm_segment", "Net revenue (£)"))
    right.dataframe(
        segments[["rfm_segment", "total_customers", "total_orders", "net_revenue_per_customer"]],
        hide_index=True,
        column_config={
            "rfm_segment": "Segment",
            "total_customers": st.column_config.NumberColumn("Customers", format="localized"),
            "total_orders": st.column_config.NumberColumn("Orders", format="localized"),
            "net_revenue_per_customer": st.column_config.NumberColumn("Net per customer", format="£%.0f"),
        },
    )

    st.subheader("Cohort retention")
    cohorts = load("customer_cohort_retention")
    cohorts["cohort"] = pd.to_datetime(cohorts["cohort_month"]).dt.strftime("%Y-%m")
    st.altair_chart(
        alt.Chart(cohorts[cohorts["months_since_first_order"] > 0])
        .mark_rect()
        .encode(
            x=alt.X(
                "months_since_first_order:O",
                title="Months since first order",
                axis=alt.Axis(labelAngle=0, labelOverlap=True),
            ),
            y=alt.Y("cohort:O", title="First order"),
            color=alt.Color(
                "retention_pct:Q",
                title="Ordered (%)",
                scale=alt.Scale(range=["#cce3fd", "#257de0", "#0e3d7e"]),
            ),
            tooltip=[
                alt.Tooltip("cohort:O", title="First order"),
                alt.Tooltip("months_since_first_order:O", title="Months since"),
                alt.Tooltip("cohort_size:Q", title="Cohort size", format=","),
                alt.Tooltip("active_customers:Q", title="Ordered", format=","),
                alt.Tooltip("retention_pct:Q", title="Ordered (%)", format=".1f"),
            ],
        )
        .properties(height=alt.Step(24))
    )
    st.caption(
        "The first cohort includes customers who first ordered before the data starts, "
        "so it looks more loyal than later ones. The last month of data is incomplete."
    )


def products_and_countries() -> None:
    top = st.slider("Show top", 5, 20, 10, width=300)
    st.subheader("Products by net revenue")
    products = load("product_performance_metrics").nlargest(top, "net_revenue")
    products["name"] = products["description"] + " (" + products["stock_code"] + ")"
    st.altair_chart(bar_chart(products, "net_revenue", "name", "Net revenue (£)"))

    st.subheader("Countries by revenue, excluding the UK")
    countries = load("geographic_sales_metrics")
    uk_share = countries.loc[countries["country"] == "United Kingdom", "revenue_pct"].sum()
    abroad = countries[countries["country"] != "United Kingdom"].nlargest(top, "total_revenue")
    st.altair_chart(bar_chart(abroad, "total_revenue", "country", "Revenue (£)"))
    st.caption(f"The United Kingdom makes {uk_share:.1f}% of revenue.")


def data_quality() -> None:
    st.subheader("What the sales figures leave out")
    rejected = load("rejected_transactions_summary").sort_values("line_count", ascending=False)
    rejected["reject_reason"] = rejected["reject_reason"].map(REJECT_LABELS)
    st.dataframe(
        rejected,
        hide_index=True,
        column_config={
            "reject_reason": "Reason",
            "line_count": st.column_config.NumberColumn("Lines", format="localized"),
            "line_value": st.column_config.NumberColumn("Value (£)", format="localized"),
        },
    )
    st.caption(
        "Sales without a customer ID are real revenue. They are left out because RFM needs a customer."
    )


st.set_page_config(page_title="Sales dashboard", layout="wide")
st.title("Sales dashboard")
for tab, render in zip(
    st.tabs(["Overview", "Customers", "Products and countries", "Data quality"]),
    [overview, customers, products_and_countries, data_quality],
    strict=True,
):
    with tab:
        render()
