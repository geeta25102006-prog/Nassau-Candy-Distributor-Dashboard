
import streamlit as st
import pandas as pd
from pathlib import Path

# Page Configuration
st.set_page_config(
    page_title="Nassau Candy Dashboard",
    page_icon="🍫",
    layout="wide"
)

# Load Dataset
@st.cache_data
def load_data():
    file_path = Path(__file__).parent / "Nassau Candy Distributor.csv"
    data = pd.read_csv(file_path)
    data["Order Date"] = pd.to_datetime(
        data["Order Date"], format="mixed", errors="coerce"
    )
    return data

try:
    df = load_data()
except FileNotFoundError:
    st.error("CSV file not found. Keep the CSV in the same folder as app.py.")
    st.stop()

# Dashboard Title
st.title("🍫 Nassau Candy Distributor")
st.subheader("Product Line Profitability & Margin Analysis")

st.write(
    "This dashboard analyzes sales, gross profit, "
    "cost and profit margins to identify profitable products."
)


# Sidebar Filters
st.sidebar.header("Dashboard Filters")

# Date Range Selector
valid_dates = df["Order Date"].dropna()

if valid_dates.empty:
    st.error("No valid Order Dates found in dataset.")
    st.stop()

min_date = valid_dates.min().date()
max_date = valid_dates.max().date()

date_range = st.sidebar.date_input(
    "Select Date Range",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date
)

# Division Filter
divisions = st.sidebar.multiselect(
    "Select Division",
    sorted(df["Division"].dropna().unique()),
    default=sorted(df["Division"].dropna().unique())
)

# Region Filter (Existing Feature)
regions = st.sidebar.multiselect(
    "Select Region",
    sorted(df["Region"].dropna().unique()),
    default=sorted(df["Region"].dropna().unique())
)

# Product Search
product_search = st.sidebar.text_input(
    "Search Product",
    placeholder="Enter product name..."
)

# Margin Threshold Slider
margin_threshold = st.sidebar.slider(
    "Minimum Profit Margin (%)",
    min_value=0,
    max_value=100,
    value=0,
    step=5
)

# Apply Date Filter
if len(date_range) == 2:
    start_date, end_date = date_range
else:
    start_date = date_range[0]
    end_date = date_range[0]

filtered_df = df[
    (df["Order Date"].dt.date >= start_date) &
    (df["Order Date"].dt.date <= end_date) &
    (df["Division"].isin(divisions)) &
    (df["Region"].isin(regions))
].copy()

# Calculate Product-level Profit Margin
product_margins = (
    filtered_df.groupby("Product Name")
    .apply(
        lambda x: (
            x["Gross Profit"].sum() /
            x["Sales"].sum() * 100
            if x["Sales"].sum() != 0 else 0
        ),
        include_groups=False
    )
)

# Apply Margin Threshold
eligible_products = product_margins[
    product_margins >= margin_threshold
].index

filtered_df = filtered_df[
    filtered_df["Product Name"].isin(eligible_products)
]

# Apply Product Search
if product_search:
    filtered_df = filtered_df[
        filtered_df["Product Name"].str.contains(
            product_search,
            case=False,
            na=False
        )
    ]

if filtered_df.empty:
    st.warning("No data available for selected filters.")
    st.stop()


# Calculate Metrics
total_sales = filtered_df["Sales"].sum()
total_profit = filtered_df["Gross Profit"].sum()
total_units = filtered_df["Units"].sum()
profit_margin = (
    total_profit / total_sales * 100 if total_sales else 0
)

# KPI Metrics
st.header("Key Performance Indicators")

col1, col2, col3, col4 = st.columns(4)

col1.metric("Total Sales", f"${total_sales:,.2f}")
col2.metric("Gross Profit", f"${total_profit:,.2f}")
col3.metric("Total Units", f"{total_units:,}")
col4.metric("Profit Margin", f"{profit_margin:.2f}%")

st.divider()

# Sales Analysis
st.header("📊 Sales Analysis")

sales_by_division = (
    filtered_df.groupby("Division")["Sales"]
    .sum()
    .sort_values(ascending=False)
)

st.subheader("Sales by Division")
st.bar_chart(sales_by_division)

# Profit Analysis
st.header("💰 Profit Analysis")

profit_by_region = (
    filtered_df.groupby("Region")["Gross Profit"]
    .sum()
    .sort_values(ascending=False)
)

st.subheader("Gross Profit by Region")
st.bar_chart(profit_by_region)

# Product Analysis
st.header("🍬 Product-wise Analysis")

product_analysis = (
    filtered_df.groupby("Product Name")
    .agg({
        "Sales": "sum",
        "Gross Profit": "sum",
        "Units": "sum"
    })
    .sort_values("Gross Profit", ascending=False)
)

st.subheader("Top 10 Profitable Products")
st.bar_chart(
    product_analysis.head(10),
    y="Gross Profit"
)

# Profit Margin Analysis
product_analysis["Profit Margin (%)"] = (
    product_analysis["Gross Profit"] /
    product_analysis["Sales"] * 100
)

st.subheader("Product Profitability Table")
st.dataframe(
    product_analysis.style.format({
        "Sales": "${:,.2f}",
        "Gross Profit": "${:,.2f}",
        "Units": "{:,.0f}",
        "Profit Margin (%)": "{:.2f}%"
    }),
    use_container_width=True
)

# Monthly Sales Trend
st.header("📈 Monthly Sales Trend")

monthly_sales = (
    filtered_df.dropna(subset=["Order Date"])
    .set_index("Order Date")
    .resample("ME")["Sales"]
    .sum()
)

st.line_chart(monthly_sales)

# Product Profitability Overview
st.header("🏆 Product Profitability Overview")

# Product-level Margin Leaderboard
profit_leaderboard = product_analysis.copy()

profit_leaderboard = profit_leaderboard.sort_values(
    "Profit Margin (%)",
    ascending=False
)

st.subheader("🥇 Product-level Margin Leaderboard")

st.dataframe(
    profit_leaderboard.head(15).style.format({
        "Sales": "${:,.2f}",
        "Gross Profit": "${:,.2f}",
        "Units": "{:,.0f}",
        "Profit Margin (%)": "{:.2f}%"
    }),
    use_container_width=True
)

# Calculate Profit Contribution
profit_contribution = product_analysis.copy()

profit_contribution["Profit Contribution (%)"] = (
    profit_contribution["Gross Profit"] / total_profit * 100
    if total_profit != 0 else 0
)

# Profit Contribution Chart
top_contribution = (
    profit_contribution
    .sort_values("Gross Profit", ascending=False)
    .head(10)
)

st.subheader("💰 Profit Contribution by Product")

st.bar_chart(
    top_contribution,
    y="Profit Contribution (%)"
)

# Top 10 Products by Profit Margin
top_margin = (
    product_analysis[product_analysis["Sales"] > 0]
    .sort_values("Profit Margin (%)", ascending=False)
    .head(10)
)

st.subheader("📊 Top 10 Products by Profit Margin")

st.bar_chart(
    top_margin,
    y="Profit Margin (%)"
)

# Dataset Preview
st.header("Dataset Preview")
st.dataframe(filtered_df.head(20), use_container_width=True)

st.success("Dashboard Loaded Successfully!")



