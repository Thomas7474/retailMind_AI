
import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

file_path = BASE_DIR / "dataset" / "test_predictions.csv"

df = pd.read_csv(file_path)

df["Date"] = pd.to_datetime(df["Date"])

df["actual_sale"] = df["units_sold"] > 0

df["predicted_sale"] = df["sale_probability"] >= 0.60

# Group all products by date
daily = df.groupby("Date").agg(
    actual_sale_rate=("actual_sale", "mean"),
    predicted_sale_rate=("predicted_sale", "mean"),
    average_sale_probability=("sale_probability", "mean"),
    actual_units=("units_sold", "sum"),
    predicted_units=("hard_threshold_demand", "sum")
)

daily["actual_sale_rate"] *= 100
daily["predicted_sale_rate"] *= 100

print("\n========== DATE-WISE CLASSIFICATION ANALYSIS ==========")

print(
    daily.round(2).to_string()
)

print("\n========== MONTH-WISE SUMMARY ==========")

df["Month"] = df["Date"].dt.month

monthly = df.groupby("Month").agg(
    actual_sale_rate=("actual_sale", "mean"),
    average_probability=("sale_probability", "mean"),
    actual_units=("units_sold", "sum"),
    predicted_units=("hard_threshold_demand", "sum")
)

monthly["actual_sale_rate"] *= 100

print(monthly.round(2).to_string())

print("\nAnalysis completed!")
