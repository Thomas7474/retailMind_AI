
import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

file_path = BASE_DIR / "dataset" / "test_predictions.csv"
sales_path = BASE_DIR / "dataset" / "proceeded" / "daily_product_sales.csv"

predictions = pd.read_csv(file_path)
sales = pd.read_csv(sales_path, dtype={"StockCode": str})

predictions["Date"] = pd.to_datetime(predictions["Date"])
sales["Date"] = pd.to_datetime(sales["Date"])

# Products with largest forecasting errors
top_products = ["23084", "22197", "22086", "23582", "20668"]

print("\n========== PRODUCT ERROR INVESTIGATION ==========")

for product in top_products:

    product_predictions = predictions[
        predictions["StockCode"].astype(str) == product
    ].sort_values("Date")

    history = sales[
        sales["StockCode"].astype(str) == product
    ].sort_values("Date")

    print(f"\n\nPRODUCT: {product}")

    print("\nHistorical sales:")
    print("Number of records:", len(history))
    print("Total units sold:", history["units_sold"].sum())
    print("Average daily sales:", round(history["units_sold"].mean(), 2))
    print("Maximum daily sales:", history["units_sold"].max())

    print("\nTest-period performance:")

    print(
        product_predictions[
            [
                "Date",
                "units_sold",
                "sale_probability",
                "predicted_quantity_if_sale",
                "hard_threshold_demand"
            ]
        ].to_string(index=False)
    )
