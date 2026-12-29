
import pandas as pd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

df = pd.read_csv(
    BASE_DIR / "dataset" / "test_feature_debug.csv"
)

df["Date"] = pd.to_datetime(df["Date"])

print("\n========== MONTH-WISE FEATURE ANALYSIS ==========")

print(
    df.groupby(df["Date"].dt.month)[
        [
            "lag_1",
            "lag_7",
            "lag_14",
            "lag_28",
            "rolling_mean_7",
            "rolling_mean_28",
            "sale_probability"
        ]
    ].mean().round(3)
)

print("\n========== DATE-WISE MONTH AND WEEKDAY ==========")

print(
    df.groupby("Date").agg(
        month=("Date", lambda x: x.iloc[0].month),
        weekday=("Date", lambda x: x.iloc[0].dayofweek),
        average_probability=("sale_probability", "mean"),
        average_lag_1=("lag_1", "mean"),
        average_rolling_7=("rolling_mean_7", "mean")
    ).round(3).to_string()
)

print("\nFeature shift investigation completed!")
