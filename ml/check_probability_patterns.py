
import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

df = pd.read_csv(
    BASE_DIR / "dataset" / "test_feature_debug.csv",
    parse_dates=["Date"]
)

# Attach actual demand
predictions = pd.read_csv(
    BASE_DIR / "dataset" / "test_predictions.csv",
    parse_dates=["Date"]
)

df = df.merge(
    predictions[["StockCode", "Date", "units_sold"]],
    on=["StockCode", "Date"],
    how="left"
)

# ==========================================
# 1. DAILY PROBABILITY PATTERN
# ==========================================

daily = df.groupby("Date").agg(
    actual_sale_rate=("units_sold", lambda x: (x > 0).mean()),
    predicted_probability=("sale_probability", "mean"),
    avg_lag_7=("lag_7", "mean"),
    avg_rolling_7=("rolling_mean_7", "mean"),
    avg_rolling_28=("rolling_mean_28", "mean"),
    avg_lag_28=("lag_28", "mean")
)

print("\n========== DAILY COMPARISON ==========")
print(daily.loc["2011-11-24":"2011-12-09"].round(4).to_string())


# ==========================================
# 2. WEEKDAY COMPARISON
# ==========================================

df["month_name"] = df["Date"].dt.month_name()

weekday = df.groupby(
    ["month_name", "day_of_week"]
).agg(
    actual_sale_rate=("units_sold", lambda x: (x > 0).mean()),
    avg_probability=("sale_probability", "mean"),
    avg_lag_7=("lag_7", "mean"),
    avg_rolling_7=("rolling_mean_7", "mean"),
    avg_rolling_28=("rolling_mean_28", "mean")
)

print("\n========== WEEKDAY COMPARISON ==========")
print(weekday.round(4).to_string())


# ==========================================
# 3. NOVEMBER VS DECEMBER FEATURE DISTRIBUTION
# ==========================================

df["month"] = df["Date"].dt.month

features = [
    "lag_1",
    "lag_7",
    "lag_14",
    "lag_28",
    "rolling_mean_7",
    "rolling_mean_28",
    "day_of_week",
    "month"
]

print("\n========== MONTHLY FEATURE DISTRIBUTION ==========")

monthly = df.groupby("month")[features].mean()
print(monthly.round(4).to_string())


# ==========================================
# 4. PROBABILITY DISTRIBUTION
# ==========================================

print("\n========== PROBABILITY DISTRIBUTION ==========")

df["month_name"] = df["Date"].dt.month_name()

for month in ["November", "December"]:
    values = df.loc[
        df["month_name"] == month,
        "sale_probability"
    ]

    print(f"\n{month}")
    print(values.describe().round(4))


print("\nANALYSIS COMPLETED!")
