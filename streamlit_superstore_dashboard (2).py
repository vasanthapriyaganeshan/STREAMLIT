import streamlit as st
import pandas as pd
import plotly.express as px
from pathlib import Path

st.set_page_config(page_title="Superstore Sales Dashboard", page_icon="📊", layout="wide")

st.title("📊 Superstore Sales Dashboard")
st.caption("Interactive analysis of sales, profit, products, customers and regions.")

DEFAULT_PATH = r"C:\Users\vasan\OneDrive\Desktop\Sample - Superstore.csv"

@st.cache_data
def load_data(uploaded_file=None, file_path=None):
    if uploaded_file is not None:
        data = pd.read_csv(uploaded_file, encoding="latin1")
    else:
        data = pd.read_csv(file_path, encoding="latin1")
    data.columns = data.columns.str.strip()
    data["Order Date"] = pd.to_datetime(data["Order Date"], errors="coerce")
    data["Ship Date"] = pd.to_datetime(data["Ship Date"], errors="coerce")
    for col in ["Sales", "Profit", "Quantity", "Discount"]:
        data[col] = pd.to_numeric(data[col], errors="coerce")
    return data.dropna(subset=["Order Date"])

with st.sidebar:
    st.header("⚙️ Dashboard Filters")
    uploaded = st.file_uploader("Upload Superstore CSV", type=["csv"])
    if uploaded is None:
        st.caption("Or use the default file path:")
        st.code(DEFAULT_PATH, language=None)

try:
    if uploaded is not None:
        df = load_data(uploaded_file=uploaded)
    elif Path(DEFAULT_PATH).exists():
        df = load_data(file_path=DEFAULT_PATH)
    elif Path("Sample - Superstore.csv").exists():
        df = load_data(file_path="Sample - Superstore.csv")
    else:
        st.info("Upload your Sample - Superstore.csv file using the uploader in the left sidebar.")
        st.stop()
except Exception as e:
    st.error(f"Could not read the CSV file: {e}")
    st.stop()

with st.sidebar:
    min_date = df["Order Date"].min().date()
    max_date = df["Order Date"].max().date()
    date_range = st.date_input("Order date range", value=(min_date, max_date),
                               min_value=min_date, max_value=max_date)
    regions = st.multiselect("Region", sorted(df["Region"].dropna().unique()),
                             default=sorted(df["Region"].dropna().unique()))
    categories = st.multiselect("Category", sorted(df["Category"].dropna().unique()),
                                default=sorted(df["Category"].dropna().unique()))
    segments = st.multiselect("Customer segment", sorted(df["Segment"].dropna().unique()),
                              default=sorted(df["Segment"].dropna().unique()))

filtered = df.copy()
if isinstance(date_range, (tuple, list)) and len(date_range) == 2:
    start_date, end_date = date_range
    filtered = filtered[filtered["Order Date"].dt.date.between(start_date, end_date)]
if regions:
    filtered = filtered[filtered["Region"].isin(regions)]
else:
    filtered = filtered.iloc[0:0]
if categories:
    filtered = filtered[filtered["Category"].isin(categories)]
else:
    filtered = filtered.iloc[0:0]
if segments:
    filtered = filtered[filtered["Segment"].isin(segments)]
else:
    filtered = filtered.iloc[0:0]

if filtered.empty:
    st.warning("No records match the selected filters. Please change the filters.")
    st.stop()

# KPI cards
sales = filtered["Sales"].sum()
profit = filtered["Profit"].sum()
orders = filtered["Order ID"].nunique()
quantity = filtered["Quantity"].sum()
customers = filtered["Customer ID"].nunique()
margin = (profit / sales * 100) if sales else 0

k1, k2, k3, k4, k5, k6 = st.columns(6)
k1.metric("Total Sales", f"${sales:,.2f}")
k2.metric("Total Profit", f"${profit:,.2f}")
k3.metric("Orders", f"{orders:,}")
k4.metric("Quantity Sold", f"{quantity:,}")
k5.metric("Customers", f"{customers:,}")
k6.metric("Profit Margin", f"{margin:.2f}%")

st.divider()
st.subheader("📈 Sales and Profit Analysis")

# Prepare date aggregations
monthly = (filtered.set_index("Order Date").resample("MS")
           .agg(Sales=("Sales", "sum"), Profit=("Profit", "sum")).reset_index())
yearly = (filtered.assign(Year=filtered["Order Date"].dt.year)
          .groupby("Year", as_index=False).agg(Sales=("Sales", "sum"), Profit=("Profit", "sum")))

c1, c2 = st.columns(2)
with c1:
    fig = px.bar(filtered.groupby("Category", as_index=False)["Sales"].sum(),
                 x="Category", y="Sales", color="Category",
                 title="1. Sales by Category", text_auto=".2s")
    st.plotly_chart(fig, use_container_width=True)
with c2:
    fig = px.bar(filtered.groupby("Category", as_index=False)["Profit"].sum(),
                 x="Category", y="Profit", color="Category",
                 title="2. Profit by Category", text_auto=".2s")
    st.plotly_chart(fig, use_container_width=True)

c1, c2 = st.columns(2)
with c1:
    region_data = filtered.groupby("Region", as_index=False)["Sales"].sum()
    fig = px.pie(region_data, names="Region", values="Sales",
                 title="3. Sales Share by Region", hole=0.35)
    st.plotly_chart(fig, use_container_width=True)
with c2:
    fig = px.line(monthly, x="Order Date", y="Sales", markers=True,
                  title="4. Monthly Sales Trend")
    st.plotly_chart(fig, use_container_width=True)

c1, c2 = st.columns(2)
with c1:
    subcat = filtered.groupby("Sub-Category", as_index=False)["Profit"].sum().sort_values("Profit")
    fig = px.bar(subcat, x="Profit", y="Sub-Category", orientation="h",
                 color="Profit", title="5. Profit by Sub-Category")
    st.plotly_chart(fig, use_container_width=True)
with c2:
    segment_data = filtered.groupby("Segment", as_index=False)["Sales"].sum()
    fig = px.pie(segment_data, names="Segment", values="Sales",
                 title="6. Sales Share by Customer Segment", hole=0.35)
    st.plotly_chart(fig, use_container_width=True)

c1, c2 = st.columns(2)
with c1:
    fig = px.scatter(filtered, x="Discount", y="Profit", color="Category",
                     size="Sales", hover_data=["Product Name", "Sub-Category"],
                     title="7. Discount vs Profit")
    st.plotly_chart(fig, use_container_width=True)
with c2:
    state_data = filtered.groupby("State", as_index=False)["Sales"].sum().nlargest(15, "Sales")
    fig = px.bar(state_data.sort_values("Sales"), x="Sales", y="State",
                 orientation="h", title="8. Top 15 States by Sales")
    st.plotly_chart(fig, use_container_width=True)

c1, c2 = st.columns(2)
with c1:
    qty_data = filtered.groupby("Category", as_index=False)["Quantity"].sum()
    fig = px.bar(qty_data, x="Category", y="Quantity", color="Category",
                 title="9. Quantity Sold by Category", text_auto=True)
    st.plotly_chart(fig, use_container_width=True)
with c2:
    product_data = (filtered.groupby("Product Name", as_index=False)["Sales"].sum()
                    .nlargest(10, "Sales").sort_values("Sales"))
    fig = px.bar(product_data, x="Sales", y="Product Name", orientation="h",
                 title="10. Top 10 Products by Sales")
    st.plotly_chart(fig, use_container_width=True)

c1, c2 = st.columns(2)
with c1:
    fig = px.scatter(filtered, x="Sales", y="Profit", color="Category",
                     size="Quantity", hover_data=["Product Name", "Region"],
                     title="11. Sales vs Profit")
    st.plotly_chart(fig, use_container_width=True)
with c2:
    fig = px.line(yearly, x="Year", y="Sales", markers=True,
                  title="12. Yearly Sales Comparison")
    st.plotly_chart(fig, use_container_width=True)

st.divider()
st.subheader("📋 Filtered Data")
st.caption(f"Showing {len(filtered):,} rows from {len(df):,} total records.")
st.dataframe(filtered, use_container_width=True, hide_index=True)

csv = filtered.to_csv(index=False).encode("utf-8")
st.download_button("⬇️ Download filtered data as CSV", data=csv,
                   file_name="superstore_filtered_data.csv", mime="text/csv")
