
import pandas as pd
import numpy as np
from pathlib import Path
from sklearn.metrics import mean_absolute_error, mean_squared_error

# ==========================================
# 1. LOAD DATA
# ==========================================

BASE_DIR = Path(__file__).resolve().parent.parent
file_path = BASE_DIR / "dataset" / "test_predictions.csv"

df = pd.read_csv(file_path)

actual = df["units_sold"]
predicted = df["hard_threshold_demand"]
probability = df["sale_probability"]

errors = np.abs(actual - predicted)

# ==========================================
# 2. BASIC STATISTICS
# ==========================================

print("\n========== DATA OVERVIEW ==========")

print("Total records:", len(df))
print("Unique products:", df["StockCode"].nunique())
print("Total actual units:", actual.sum())
print("Total predicted units:", predicted.sum())

# ==========================================
# 3. ZERO DEMAND ANALYSIS
# ==========================================

zero_actual = actual == 0
zero_predicted = predicted == 0

print("\n========== ZERO DEMAND ANALYSIS ==========")

print("Actual zero-sales records:", zero_actual.sum())
print("Predicted zero-demand records:", zero_predicted.sum())

print(
    "False positive predictions:",
    (zero_actual & ~zero_predicted).sum()
)

print(
    "Correctly predicted zero-sales records:",
    (zero_actual & zero_predicted).sum()
)

# ==========================================
# 4. POSITIVE DEMAND ANALYSIS
# ==========================================

positive_actual = actual > 0

print("\n========== POSITIVE DEMAND ANALYSIS ==========")

print("Actual positive-sales records:", positive_actual.sum())

print(
    "Average actual demand:",
    round(actual[positive_actual].mean(), 3)
)

print(
    "Average predicted demand on positive-sales days:",
    round(predicted[positive_actual].mean(), 3)
)

print(
    "MAE on positive-sales days:",
    round(mean_absolute_error(
        actual[positive_actual],
        predicted[positive_actual]
    ), 3)
)

# ==========================================
# 5. OVERALL FORECAST METRICS
# ==========================================

mae = mean_absolute_error(actual, predicted)

rmse = np.sqrt(mean_squared_error(actual, predicted))

wape = (
    errors.sum() / actual.sum()
) * 100

print("\n========== FORECAST METRICS ==========")

print("MAE:", round(mae, 3))
print("RMSE:", round(rmse, 3))
print("WAPE:", round(wape, 2), "%")

# ==========================================
# 6. OVERPREDICTION / UNDERPREDICTION
# ==========================================

over = predicted > actual
under = predicted < actual
exact = predicted == actual

print("\n========== PREDICTION BEHAVIOUR ==========")

print("Overpredictions:", over.sum())
print("Underpredictions:", under.sum())
print("Exact predictions:", exact.sum())

print(
    "Average prediction bias:",
    round((predicted - actual).mean(), 3)
)

# ==========================================
# 7. LARGEST FORECASTING ERRORS
# ==========================================

df["absolute_error"] = errors

largest_errors = df.sort_values(
    "absolute_error",
    ascending=False
).head(10)

print("\n========== TOP 10 FORECASTING ERRORS ==========")

print(
    largest_errors[
        [
            "StockCode",
            "Date",
            "units_sold",
            "hard_threshold_demand",
            "absolute_error"
        ]
    ].to_string(index=False)
)

# ==========================================
# 8. PRODUCT-WISE PERFORMANCE
# ==========================================

product_errors = (
    df.groupby("StockCode")
    .agg(
        actual_units=("units_sold", "sum"),
        predicted_units=("hard_threshold_demand", "sum"),
        MAE=("absolute_error", "mean")
    )
    .sort_values("MAE", ascending=False)
)

print("\n========== TOP 10 PRODUCTS BY MAE ==========")

print(product_errors.head(10))

print("\nDiagnostics completed!")
