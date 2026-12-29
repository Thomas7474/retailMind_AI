
import pandas as pd
import numpy as np
from pathlib import Path
from sklearn.metrics import mean_absolute_error

BASE_DIR = Path(__file__).resolve().parent.parent

df = pd.read_csv(
    BASE_DIR / "dataset" / "test_predictions.csv"
)

actual = df["units_sold"]
predicted = df["predicted_quantity_if_sale"]
hard = df["hard_threshold_demand"]

# ==========================================
# 1. QUANTITY PREDICTION ON POSITIVE DAYS
# ==========================================

positive = df[actual > 0].copy()

print("\n========== POSITIVE DEMAND ANALYSIS ==========")

print("Actual average:",
      round(positive["units_sold"].mean(), 3))

print("Conditional predicted average:",
      round(positive["predicted_quantity_if_sale"].mean(), 3))

print("Conditional MAE:",
      round(mean_absolute_error(
          positive["units_sold"],
          positive["predicted_quantity_if_sale"]
      ), 3))


# ==========================================
# 2. ERROR BY ACTUAL DEMAND RANGE
# ==========================================

bins = [0, 1, 5, 10, 25, 50, 100, 500, 1000, float("inf")]

labels = [
    "1",
    "2-5",
    "6-10",
    "11-25",
    "26-50",
    "51-100",
    "101-500",
    "501-1000",
    "1000+"
]

positive["demand_range"] = pd.cut(
    positive["units_sold"],
    bins=bins,
    labels=labels,
    include_lowest=True
)

range_analysis = positive.groupby(
    "demand_range", observed=False
).agg(
    records=("units_sold", "count"),
    actual_average=("units_sold", "mean"),
    predicted_average=("predicted_quantity_if_sale", "mean"),
    actual_total=("units_sold", "sum"),
    predicted_total=("predicted_quantity_if_sale", "sum")
)

range_analysis["MAE"] = positive.groupby(
    "demand_range", observed=False
).apply(
    lambda x: mean_absolute_error(
        x["units_sold"],
        x["predicted_quantity_if_sale"]
    ),
    include_groups=False
)

print("\n========== ERROR BY DEMAND RANGE ==========")
print(range_analysis.round(2).to_string())


# ==========================================
# 3. TOP UNDERPREDICTED RECORDS
# ==========================================

positive["underprediction"] = (
    positive["units_sold"]
    - positive["predicted_quantity_if_sale"]
)

print("\n========== TOP 15 UNDERPREDICTIONS ==========")

print(
    positive.nlargest(15, "underprediction")[
        [
            "StockCode",
            "Date",
            "units_sold",
            "predicted_quantity_if_sale",
            "hard_threshold_demand"
        ]
    ].to_string(index=False)
)


# ==========================================
# 4. HOW MUCH DO LARGE DEMAND DAYS CONTRIBUTE?
# ==========================================

large_demand = positive[
    positive["units_sold"] > 100
]

print("\n========== LARGE DEMAND CONTRIBUTION ==========")

print("Records above 100 units:", len(large_demand))

print("Percentage of positive records:",
      round(len(large_demand) / len(positive) * 100, 2), "%")

print("Percentage of actual total demand:",
      round(large_demand["units_sold"].sum()
            / positive["units_sold"].sum() * 100, 2), "%")

print("Actual units:", large_demand["units_sold"].sum())

print("Predicted units:",
      round(large_demand["predicted_quantity_if_sale"].sum(), 2))

print("\nANALYSIS COMPLETED!")
