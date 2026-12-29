
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path

# Project directory
BASE_DIR = Path(__file__).resolve().parent.parent

# Load processed dataset
file_path = (
    BASE_DIR
    / "dataset"
    / "proceeded"
    / "daily_product_sales.csv"
)

df = pd.read_csv(file_path)

df["Date"] = pd.to_datetime(df["Date"])

print("\n========== DATASET OVERVIEW ==========")

print("Total records:", len(df))
print("Unique products:", df["StockCode"].nunique())
print("Date range:", df["Date"].min(), "to", df["Date"].max())

# ------------------------------------
# 1. TOP 10 PRODUCTS BY REVENUE
# ------------------------------------

top_revenue = (
    df.groupby("Description")["revenue"]
    .sum()
    .sort_values(ascending=False)
    .head(10)
)

print("\nTOP 10 PRODUCTS BY REVENUE")
print(top_revenue)

plt.figure(figsize=(12, 6))
top_revenue.sort_values().plot(kind="barh")
plt.title("Top 10 Products by Revenue")
plt.xlabel("Revenue")
plt.tight_layout()
plt.savefig(BASE_DIR / "dataset" / "top_products_revenue.png")
plt.close()

# ------------------------------------
# 2. TOP 10 PRODUCTS BY UNITS SOLD
# ------------------------------------

top_units = (
    df.groupby("Description")["units_sold"]
    .sum()
    .sort_values(ascending=False)
    .head(10)
)

print("\nTOP 10 PRODUCTS BY UNITS SOLD")
print(top_units)

plt.figure(figsize=(12, 6))
top_units.sort_values().plot(kind="barh")
plt.title("Top 10 Products by Units Sold")
plt.xlabel("Units Sold")
plt.tight_layout()
plt.savefig(BASE_DIR / "dataset" / "top_products_units.png")
plt.close()

# ------------------------------------
# 3. DAILY SALES TREND
# ------------------------------------

daily_trend = (
    df.groupby("Date")["units_sold"]
    .sum()
    .sort_index()
)

plt.figure(figsize=(14, 6))
daily_trend.plot()
plt.title("Daily Retail Sales Trend")
plt.xlabel("Date")
plt.ylabel("Units Sold")
plt.tight_layout()
plt.savefig(BASE_DIR / "dataset" / "daily_sales_trend.png")
plt.close()

# ------------------------------------
# 4. MONTHLY SALES
# ------------------------------------

monthly_sales = (
    df.set_index("Date")
    .resample("ME")["units_sold"]
    .sum()
)

print("\nMONTHLY SALES")
print(monthly_sales)

plt.figure(figsize=(12, 6))
monthly_sales.plot(kind="bar")
plt.title("Monthly Sales")
plt.xlabel("Month")
plt.ylabel("Units Sold")
plt.tight_layout()
plt.savefig(BASE_DIR / "dataset" / "monthly_sales.png")
plt.close()

# ------------------------------------
# 5. PRODUCT DEMAND STATISTICS
# ------------------------------------

product_stats = (
    df.groupby("StockCode")["units_sold"]
    .agg(["mean", "median", "std", "sum"])
)

print("\nPRODUCT DEMAND STATISTICS")
print(product_stats.describe())

# ------------------------------------
# 6. CHECK DATE COVERAGE
# ------------------------------------

print("\nDATE COVERAGE")

print("Unique dates:", df["Date"].nunique())

all_dates = pd.date_range(
    df["Date"].min(),
    df["Date"].max(),
    freq="D"
)

print("Calendar days:", len(all_dates))
print("Dates with sales:", df["Date"].nunique())
print("Dates without recorded sales:",
      len(all_dates) - df["Date"].nunique())

print("\nEDA COMPLETED!")
print("Charts saved inside dataset folder.")
