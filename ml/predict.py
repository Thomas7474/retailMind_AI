
import json
import joblib
import pandas as pd
import numpy as np

from pathlib import Path
from xgboost import XGBClassifier, XGBRegressor


BASE_DIR = Path(__file__).resolve().parent.parent
MODEL_DIR = BASE_DIR / "ml" / "models"
ACTIVE_MODEL_FILE = BASE_DIR / "ml" / "active_model.json"


FEATURES = [
    "product_id",
    "lag_1",
    "lag_7",
    "lag_14",
    "lag_28",
    "rolling_mean_7",
    "rolling_mean_28",
    "day_of_week",
    "day"
]


def get_model_directory(model_dir=None):

    if model_dir is not None:
        directory = Path(model_dir)

        if not directory.is_absolute():
            directory = BASE_DIR / directory

        return directory

    if ACTIVE_MODEL_FILE.exists():

        with open(ACTIVE_MODEL_FILE, "r", encoding="utf-8") as file:
            active_model = json.load(file)

        model_path = active_model.get("model_dir")

        if not model_path:
            raise ValueError(
                "Active model configuration does not contain model_dir"
            )

        directory = Path(model_path)

        if not directory.is_absolute():
            directory = BASE_DIR / directory

        return directory

    return MODEL_DIR


def load_models(model_dir=None):

    model_directory = get_model_directory(model_dir)

    classifier_path = model_directory / "demand_classifier.json"
    regressor_path = model_directory / "demand_quantity_regressor.json"
    category_path = model_directory / "product_categories.pkl"
    threshold_path = model_directory / "threshold_settings.pkl"

    required_files = [
        classifier_path,
        regressor_path,
        category_path,
        threshold_path
    ]

    for file_path in required_files:
        if not file_path.exists():
            raise FileNotFoundError(
                f"Required model file not found: {file_path}"
            )

    classifier = XGBClassifier()
    classifier.load_model(classifier_path)

    regressor = XGBRegressor()
    regressor.load_model(regressor_path)

    categories = joblib.load(category_path)
    thresholds = joblib.load(threshold_path)

    if "best_mae_threshold" not in thresholds:
        raise ValueError("Saved threshold configuration is invalid")

    return (
        classifier,
        regressor,
        categories,
        thresholds["best_mae_threshold"]
    )


def generate_forecasts(sales_df, forecast_days=None, model_dir=None):

    if sales_df is None or sales_df.empty:
        raise ValueError("No historical sales data available")

    required_columns = [
        "stock_code",
        "sale_date",
        "units_sold"
    ]

    missing_columns = [
        column for column in required_columns
        if column not in sales_df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing sales columns: {missing_columns}"
        )

    classifier, regressor, categories, hard_threshold = load_models(
        model_dir
    )

    sales_df = sales_df.copy()

    sales_df["stock_code"] = (
        sales_df["stock_code"]
        .fillna("")
        .astype(str)
        .str.strip()
    )

    sales_df["sale_date"] = pd.to_datetime(
        sales_df["sale_date"],
        errors="coerce"
    )

    sales_df["units_sold"] = pd.to_numeric(
        sales_df["units_sold"],
        errors="coerce"
    )

    sales_df = sales_df.dropna(
        subset=["sale_date", "units_sold"]
    )

    sales_df = sales_df[
        (sales_df["stock_code"] != "") &
        (sales_df["units_sold"] >= 0) &
        np.isfinite(sales_df["units_sold"])
    ].copy()

    if sales_df.empty:
        raise ValueError("No valid historical sales records found")

    sales_df = (
        sales_df.groupby(
            ["stock_code", "sale_date"],
            as_index=False
        )["units_sold"]
        .sum()
    )

    max_date = sales_df["sale_date"].max()

    # Determine the next two complete calendar months
    # Use the current calendar month, not the last uploaded transaction date
    current_month = pd.Timestamp.today().to_period("M")

    # Forecast the next two complete calendar months
    first_forecast_date = (
        current_month.to_timestamp() + pd.DateOffset(months=1)
    )

    last_forecast_date = (
        first_forecast_date + pd.DateOffset(months=2) - pd.Timedelta(days=1)
    )

    # Optional explicit forecast_days for backward compatibility
    if forecast_days is not None:

        if not isinstance(forecast_days, int) or forecast_days <= 0:
            raise ValueError(
                "Forecast days must be a positive integer"
            )

        last_forecast_date = (
            first_forecast_date
            + pd.Timedelta(days=forecast_days - 1)
        )

    forecast_dates = pd.date_range(
        start=first_forecast_date,
        end=last_forecast_date,
        freq="D"
    )

    print(
        "\nForecast period:",
        first_forecast_date.date(),
        "to",
        last_forecast_date.date()
    )

    histories = {}

    for stock_code, group in sales_df.groupby("stock_code"):

        group = group.set_index("sale_date")

        date_range = pd.date_range(
            start=group.index.min(),
            end=max_date,
            freq="D"
        )

        daily_sales = (
            group["units_sold"]
            .reindex(date_range, fill_value=0)
            .astype(float)
            .tolist()
        )

        if len(daily_sales) >= 28:
            histories[stock_code] = daily_sales

    valid_categories = set(categories)

    histories = {
        stock_code: history
        for stock_code, history in histories.items()
        if stock_code in valid_categories
    }

    if not histories:
        raise ValueError(
            "No products match the trained model categories "
            "with at least 28 days of sales history"
        )

    results = []

    for forecast_date in forecast_dates:

        product_codes = []
        feature_rows = []

        for stock_code, history in histories.items():

            product_codes.append(stock_code)

            feature_rows.append({
                "lag_1": history[-1],
                "lag_7": history[-7],
                "lag_14": history[-14],
                "lag_28": history[-28],
                "rolling_mean_7": np.mean(history[-7:]),
                "rolling_mean_28": np.mean(history[-28:]),
                "day_of_week": forecast_date.day_of_week,
                "day": forecast_date.day
            })

        X = pd.DataFrame(feature_rows)

        X.insert(
            0,
            "product_id",
            pd.Categorical(
                product_codes,
                categories=categories
            )
        )

        X = X[FEATURES]

        if X["product_id"].isna().any():
            raise ValueError(
                "Product category mapping does not match the trained model"
            )

        probabilities = classifier.predict_proba(X)[:, 1]

        log_quantities = regressor.predict(X)

        quantities = np.maximum(
            np.expm1(log_quantities),
            0
        )

        expected_demand = probabilities * quantities

        hard_demand = np.where(
            probabilities >= hard_threshold,
            quantities,
            0
        )

        for index, stock_code in enumerate(product_codes):

            predicted = float(expected_demand[index])

            results.append({
                "stock_code": stock_code,
                "forecast_date": forecast_date.date(),
                "predicted_demand": round(predicted, 2),
                "hard_threshold_demand": round(
                    float(hard_demand[index]), 2
                ),
                "sale_probability": round(
                    float(probabilities[index]), 4
                )
            })

            # Feed the predicted demand into the next day's history
            histories[stock_code].append(predicted)

    print("\nForecast generation completed.")
    print("Forecast records:", len(results))

    return results
