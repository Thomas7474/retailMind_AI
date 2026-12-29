
import pandas as pd
import numpy as np
from pathlib import Path
from sklearn.metrics import mean_absolute_error, mean_squared_error

# Project paths
BASE_DIR = Path(__file__).resolve().parent.parent

file_path = BASE_DIR / "dataset" / "test_predictions.csv"

df = pd.read_csv(file_path)

actual = df["units_sold"]
predicted = df["predicted_demand"]

errors = np.abs(actual - predicted)

# ==========================================
# 1. BASIC STATISTICS
# ==========================================

print("\n========== PREDICTION DIAGNOSTICS ==========")

print("Total test records:", len(df))

print("Total actual units:", actual.sum())
print("Total predicted units:", round(predicted.sum(), 2))

print("Average actual demand:", round(actual.mean(), 3))
print("Average predicted demand:", round(predicted.mean(), 3))

# ==========================================
# 2. ZERO DEMAND ANALYSIS
# ==========================================

zero_days = (actual == 0).sum()

print("\nZERO DEMAND ANALYSIS")

print("Zero-sales records:", zero_days)

print(
    "Percentage of zero-sales records:",
    round((zero_days / len(df)) * 100, 2), "%"
)

# ==========================================
# 3. PREDICTION ERROR ANALYSIS
# ==========================================

print("\nERROR ANALYSIS")

print("MAE:", round(mean_absolute_error(actual, predicted), 3))

print(
    "RMSE:",
    round(np.sqrt(mean_squared_error(actual, predicted)), 3)
)

wape = errors.sum() / actual.sum() * 100

print("WAPE:", round(wape, 2), "%")

# Positive-demand records only
positive_mask = actual > 0

print(
    "MAE on positive-demand records:",
    round(
        mean_absolute_error(
            actual[positive_mask],
            predicted[positive_mask]
        ), 3
    )
)

# ==========================================
# 4. OVERPREDICTION / UNDERPREDICTION
# ==========================================

overpredictions = (predicted > actual).sum()
underpredictions = (predicted < actual).sum()
exact_predictions = (predicted == actual).sum()

print("\nPREDICTION DIRECTION")

print("Overpredictions:", overpredictions)
print("Underpredictions:", underpredictions)
print("Exact predictions:", exact_predictions)

print(
    "Average prediction bias:",
    round((predicted - actual).mean(), 3)
)

# ==========================================
# 5. LARGEST PREDICTION ERRORS
# ==========================================

df["absolute_error"] = errors

print("\nTOP 10 LARGEST PREDICTION ERRORS")

print(
    df.nlargest(10, "absolute_error")[
        [
            "StockCode",
            "Date",
            "units_sold",
            "predicted_demand",
            "absolute_error"
        ]
    ].to_string(index=False)
)

# ==========================================
# 6. ERROR BY PRODUCT
# ==========================================

product_errors = (
    df.groupby("StockCode")
    .apply(
        lambda group: pd.Series({
            "actual_units": group["units_sold"].sum(),
            "absolute_error": (
                group["units_sold"] -
                group["predicted_demand"]
            ).abs().sum()
        }),
        include_groups=False
    )
)

product_errors["WAPE"] = (
    product_errors["absolute_error"] /
    product_errors["actual_units"].replace(0, np.nan)
) * 100

print("\nPRODUCT ERROR SUMMARY")

print(product_errors.describe())

print("\n============================================")

########################################

print("\nZERO VS POSITIVE DEMAND DIAGNOSTICS")

zero_mask = actual == 0
positive_mask = actual > 0

# Predictions made when actual sales were zero
zero_predictions = predicted[zero_mask]

print("\nActual zero-sales records:")
print("Records:", zero_mask.sum())
print("Average predicted demand:",
      round(zero_predictions.mean(), 3))
print("Total predicted units:",
      round(zero_predictions.sum(), 2))
print("Records predicted above zero:",
      (zero_predictions > 0).sum())

# Predictions made when actual sales were positive
positive_predictions = predicted[positive_mask]

print("\nActual positive-sales records:")
print("Records:", positive_mask.sum())
print("Average actual demand:",
      round(actual[positive_mask].mean(), 3))
print("Average predicted demand:",
      round(positive_predictions.mean(), 3))
print("Total actual units:",
      round(actual[positive_mask].sum(), 2))
print("Total predicted units:",
      round(positive_predictions.sum(), 2))