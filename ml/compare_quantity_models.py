
import pandas as pd
import numpy as np
from pathlib import Path

from xgboost import XGBRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error

BASE_DIR = Path(__file__).resolve().parent.parent

# Load the already generated test features
df = pd.read_csv(
    BASE_DIR / "dataset" / "test_predictions.csv"
)

debug = pd.read_csv(
    BASE_DIR / "dataset" / "test_feature_debug.csv"
)

features = [
    "lag_1",
    "lag_7",
    "lag_14",
    "lag_28",
    "rolling_mean_7",
    "rolling_mean_28",
    "day_of_week",
    "day"
]

# Reconstruct categorical product feature
categories = pd.read_pickle(
    BASE_DIR / "ml" / "models" / "product_categories.pkl"
)

debug["product_id"] = pd.Categorical(
    debug["StockCode"],
    categories=categories
)

# Load original training data and recreate features
# We need the same training procedure and data splits.
# Therefore, this experiment uses the original train.py
# pipeline's saved feature data only if available.

print("This experiment requires the original training features.")
print("Please use the train.py modification below instead.")
