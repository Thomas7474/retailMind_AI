
import json
import joblib
import numpy as np
import pandas as pd

from pathlib import Path

from xgboost import XGBRegressor, XGBClassifier

from sklearn.metrics import (
    mean_absolute_error,
    mean_squared_error,
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    roc_auc_score
)


# ==========================================
# 1. MODEL CREATION FUNCTIONS
# ==========================================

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


def create_classifier():

    return XGBClassifier(
        objective="binary:logistic",
        eval_metric="logloss",
        n_estimators=250,
        max_depth=6,
        learning_rate=0.05,
        subsample=0.8,
        colsample_bytree=0.8,
        tree_method="hist",
        enable_categorical=True,
        random_state=42,
        n_jobs=-1
    )


def create_regressor():

    return XGBRegressor(
        objective="reg:squarederror",
        n_estimators=250,
        max_depth=8,
        learning_rate=0.05,
        subsample=0.8,
        colsample_bytree=0.8,
        tree_method="hist",
        enable_categorical=True,
        random_state=42,
        n_jobs=-1
    )


# ==========================================
# 2. EVALUATION FUNCTION
# ==========================================

def evaluate_forecast(name, actual, predicted):

    mae = mean_absolute_error(actual, predicted)

    rmse = np.sqrt(
        mean_squared_error(actual, predicted)
    )

    actual_total = np.sum(actual)

    wape = (
        np.sum(np.abs(actual - predicted)) / actual_total * 100
        if actual_total > 0
        else None
    )

    result = {
        "mae": round(float(mae), 3),
        "rmse": round(float(rmse), 3),
        "wape": round(float(wape), 2) if wape is not None else None
    }

    print(f"\n{name}")
    print("MAE:", result["mae"])
    print("RMSE:", result["rmse"])
    print("WAPE:", result["wape"])

    return result


# ==========================================
# 3. MAIN TRAINING FUNCTION
# ==========================================

def train_models(processed_df, model_dir):
    """
    Train the two-stage XGBoost demand forecasting model.

    Parameters:
        processed_df:
            Daily sales DataFrame containing:
            Date, StockCode, Description,
            units_sold, revenue, average_price

        model_dir:
            Directory where the newly trained models
            and training results will be saved.

    Returns:
        Dictionary containing training metrics and
        model information.
    """

    print("\n==========================================")
    print("RETAILMIND AI - MODEL TRAINING")
    print("==========================================")

    # ==========================================
    # 4. VALIDATE INPUT DATA
    # ==========================================

    print("\nValidating input dataset...")

    if not isinstance(processed_df, pd.DataFrame):
        raise ValueError("Input data must be a pandas DataFrame.")

    required_columns = [
        "Date",
        "StockCode",
        "units_sold"
    ]

    missing_columns = [
        column for column in required_columns
        if column not in processed_df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing training columns: {', '.join(missing_columns)}"
        )

    df = processed_df.copy()

    if df.empty:
        raise ValueError("Training dataset is empty.")

    df["Date"] = pd.to_datetime(
        df["Date"],
        errors="coerce"
    )

    df["StockCode"] = (
        df["StockCode"]
        .fillna("")
        .astype(str)
        .str.strip()
    )

    df["units_sold"] = pd.to_numeric(
        df["units_sold"],
        errors="coerce"
    )

    df = df.dropna(
        subset=["Date", "units_sold"]
    )

    df = df[
        (df["StockCode"] != "") &
        (df["units_sold"] >= 0) &
        np.isfinite(df["units_sold"])
    ].copy()

    if df.empty:
        raise ValueError("No valid sales records available for training.")

    # Aggregate duplicate product-date records
    sales = (
        df.groupby(
            ["StockCode", "Date"],
            as_index=False
        )["units_sold"]
        .sum()
    )

    if sales.empty:
        raise ValueError("No usable daily sales records found.")

    max_date = sales["Date"].max()
    min_date = sales["Date"].min()

    total_days = (max_date - min_date).days + 1

    if total_days < 112:
        raise ValueError(
            "At least 112 calendar days of sales history are required "
            "for reliable training, validation and testing."
        )

    print("Sales records:", len(sales))
    print("Unique products:", sales["StockCode"].nunique())
    print("Date range:", min_date.date(), "to", max_date.date())

    # ==========================================
    # 5. CREATE COMPLETE DAILY TIME SERIES
    # ==========================================

    print("\nCreating daily product time series...")

    daily_parts = []

    for stock_code, product_sales in sales.groupby("StockCode"):

        product_sales = product_sales.set_index("Date")

        date_range = pd.date_range(
            start=product_sales.index.min(),
            end=max_date,
            freq="D"
        )

        product_sales = product_sales.reindex(date_range)

        product_sales["StockCode"] = stock_code

        product_sales["units_sold"] = (
            product_sales["units_sold"].fillna(0)
        )

        product_sales.index.name = "Date"

        daily_parts.append(
            product_sales.reset_index()
        )

    data = pd.concat(
        daily_parts,
        ignore_index=True
    )

    data = data.sort_values(
        ["StockCode", "Date"]
    ).reset_index(drop=True)

    print("Complete daily records:", len(data))

    complete_daily_records = len(data)

    # ==========================================
    # 6. CREATE LAG FEATURES
    # ==========================================

    print("\nCreating lag features...")

    grouped_sales = data.groupby(
        "StockCode",
        observed=True
    )["units_sold"]

    data["lag_1"] = grouped_sales.shift(1)
    data["lag_7"] = grouped_sales.shift(7)
    data["lag_14"] = grouped_sales.shift(14)
    data["lag_28"] = grouped_sales.shift(28)

    # ==========================================
    # 7. CREATE ROLLING FEATURES
    # ==========================================

    print("\nCreating rolling averages...")

    data["rolling_mean_7"] = (
        data.groupby("StockCode", observed=True)["units_sold"]
        .transform(
            lambda x: x.shift(1).rolling(7).mean()
        )
    )

    data["rolling_mean_28"] = (
        data.groupby("StockCode", observed=True)["units_sold"]
        .transform(
            lambda x: x.shift(1).rolling(28).mean()
        )
    )

    # ==========================================
    # 8. CREATE DATE FEATURES
    # ==========================================

    print("\nCreating date features...")

    data["day_of_week"] = data["Date"].dt.day_of_week
    data["month"] = data["Date"].dt.month
    data["day"] = data["Date"].dt.day

    # Preserve the product category mapping
    data["product_id"] = data["StockCode"].astype("category")

    category_mapping = list(
        data["product_id"].cat.categories
    )

    # ==========================================
    # 9. PREPARE FEATURES AND TARGET
    # ==========================================

    print("\nPreparing model features...")

    data = data.dropna(
        subset=FEATURES[1:]
    ).copy()

    data["sale_occurred"] = (
        data["units_sold"] > 0
    ).astype(int)

    if data.empty:
        raise ValueError(
            "Insufficient records after feature engineering."
        )

    print("Records after feature engineering:", len(data))

    print(
        "Positive demand records:",
        int(data["sale_occurred"].sum())
    )

    # ==========================================
    # 10. CHRONOLOGICAL DATA SPLITTING
    # ==========================================

    print("\nCreating chronological data splits...")

    test_start = max_date - pd.Timedelta(days=27)

    validation_start = (
        test_start - pd.Timedelta(days=28)
    )

    train_data = data[
        data["Date"] < validation_start
    ].copy()

    validation_data = data[
        (data["Date"] >= validation_start) &
        (data["Date"] < test_start)
    ].copy()

    test_data = data[
        data["Date"] >= test_start
    ].copy()

    if train_data.empty or validation_data.empty or test_data.empty:
        raise ValueError(
            "Unable to create valid training, validation and test splits."
        )

    if train_data["sale_occurred"].nunique() < 2:
        raise ValueError(
            "Training data must contain both sales and no-sales records."
        )

    final_positive_check = train_data[
        train_data["units_sold"] > 0
    ]

    if final_positive_check.empty:
        raise ValueError(
            "No positive sales records available for quantity training."
        )

    print("\nTRAINING PERIOD")
    print(train_data["Date"].min(), "to", train_data["Date"].max())

    print("\nVALIDATION PERIOD")
    print(validation_data["Date"].min(), "to", validation_data["Date"].max())

    print("\nTESTING PERIOD")
    print(test_data["Date"].min(), "to", test_data["Date"].max())

    print("\nRecords:")
    print("Training:", len(train_data))
    print("Validation:", len(validation_data))
    print("Testing:", len(test_data))

    # ==========================================
    # 11. PREPARE FEATURES AND TARGETS
    # ==========================================

    X_train = train_data[FEATURES]
    X_val = validation_data[FEATURES]
    X_test = test_data[FEATURES]

    y_train = train_data["units_sold"]
    y_val = validation_data["units_sold"]
    y_test = test_data["units_sold"]

    y_train_class = train_data["sale_occurred"]
    y_val_class = validation_data["sale_occurred"]
    y_test_class = test_data["sale_occurred"]

    # ==========================================
    # 12. TRAIN TEMPORARY MODELS
    # ==========================================

    print("\nTraining temporary models for validation...")

    classifier = create_classifier()

    classifier.fit(
        X_train,
        y_train_class,
        verbose=False
    )

    positive_train = train_data[
        train_data["units_sold"] > 0
    ]

    log_regressor = create_regressor()

    log_regressor.fit(
        positive_train[FEATURES],
        np.log1p(positive_train["units_sold"]),
        verbose=False
    )

    raw_regressor = create_regressor()

    raw_regressor.fit(
        positive_train[FEATURES],
        positive_train["units_sold"],
        verbose=False
    )

    print("Temporary models trained!")

    # ==========================================
    # 13. VALIDATION PREDICTIONS
    # ==========================================

    print("\nGenerating validation predictions...")

    val_probabilities = classifier.predict_proba(
        X_val
    )[:, 1]

    val_log_predictions = log_regressor.predict(X_val)

    val_log_quantities = np.maximum(
        np.expm1(val_log_predictions),
        0
    )

    val_raw_quantities = np.maximum(
        raw_regressor.predict(X_val),
        0
    )

    positive_val = y_val > 0

    print("\n========== QUANTITY MODEL COMPARISON ==========")

    if positive_val.any():

        log_mae = mean_absolute_error(
            y_val[positive_val],
            val_log_quantities[positive_val]
        )

        raw_mae = mean_absolute_error(
            y_val[positive_val],
            val_raw_quantities[positive_val]
        )

        print("LOG MODEL MAE:", round(log_mae, 3))
        print("RAW MODEL MAE:", round(raw_mae, 3))

        print(
            "LOG MODEL average prediction:",
            round(val_log_quantities[positive_val].mean(), 3)
        )

        print(
            "RAW MODEL average prediction:",
            round(val_raw_quantities[positive_val].mean(), 3)
        )

    else:
        print(
            "No positive validation records. "
            "Quantity comparison skipped."
        )

    # Preserve the existing log-based model
    val_quantities = val_log_quantities

    val_expected = (
        val_probabilities * val_quantities
    )

    validation_expected_mae = mean_absolute_error(
        y_val,
        val_expected
    )

    print(
        "\nValidation expected-demand MAE:",
        round(validation_expected_mae, 3)
    )

    # ==========================================
    # 14. DEMAND RANGE COMPARISON
    # ==========================================

    print("\n========== ERROR BY DEMAND RANGE ==========")

    comparison = pd.DataFrame({
        "actual": np.asarray(y_val),
        "log_prediction": val_log_quantities,
        "raw_prediction": val_raw_quantities
    })

    positive_comparison = comparison[
        comparison["actual"] > 0
    ].copy()

    bins = [
        0, 1, 5, 10, 25, 50, 100,
        500, 1000, float("inf")
    ]

    labels = [
        "1", "2-5", "6-10", "11-25",
        "26-50", "51-100", "101-500",
        "501-1000", "1000+"
    ]

    if not positive_comparison.empty:

        positive_comparison["demand_range"] = pd.cut(
            positive_comparison["actual"],
            bins=bins,
            labels=labels,
            include_lowest=True
        )

        for demand_range, group in positive_comparison.groupby(
            "demand_range",
            observed=True
        ):

            if group.empty:
                continue

            log_range_mae = mean_absolute_error(
                group["actual"],
                group["log_prediction"]
            )

            raw_range_mae = mean_absolute_error(
                group["actual"],
                group["raw_prediction"]
            )

            print(f"\nDemand range: {demand_range}")
            print("Records:", len(group))
            print("Log model MAE:", round(log_range_mae, 2))
            print("Raw model MAE:", round(raw_range_mae, 2))

            print(
                "BETTER MODEL:",
                "RAW" if raw_range_mae < log_range_mae else "LOG"
            )

    # ==========================================
    # 15. FIND BEST CLASSIFICATION THRESHOLDS
    # ==========================================

    print("\nSearching classification thresholds...")

    thresholds = np.arange(0.10, 0.91, 0.05)

    best_f1 = -1
    best_f1_threshold = 0.5

    best_hard_mae = float("inf")
    best_mae_threshold = 0.5

    for threshold in thresholds:

        class_predictions = (
            val_probabilities >= threshold
        ).astype(int)

        current_f1 = f1_score(
            y_val_class,
            class_predictions,
            zero_division=0
        )

        hard_predictions = np.where(
            val_probabilities >= threshold,
            val_quantities,
            0
        )

        hard_mae = mean_absolute_error(
            y_val,
            hard_predictions
        )

        print(
            f"Threshold: {threshold:.2f} | "
            f"F1: {current_f1:.4f} | "
            f"Hard MAE: {hard_mae:.3f}"
        )

        if current_f1 > best_f1:
            best_f1 = current_f1
            best_f1_threshold = float(threshold)

        if hard_mae < best_hard_mae:
            best_hard_mae = hard_mae
            best_mae_threshold = float(threshold)

    print("\nBEST VALIDATION THRESHOLDS")

    print("Best F1 threshold:", best_f1_threshold)
    print("Best F1:", round(best_f1, 4))

    print("Best hard MAE threshold:", best_mae_threshold)
    print("Best hard MAE:", round(best_hard_mae, 3))

    # ==========================================
    # 16. RETRAIN FINAL MODELS
    # ==========================================

    print("\nRetraining final models...")

    final_train_data = pd.concat(
        [train_data, validation_data],
        ignore_index=True
    )

    X_final_train = final_train_data[FEATURES]

    y_final_class = final_train_data["sale_occurred"]

    final_classifier = create_classifier()

    final_classifier.fit(
        X_final_train,
        y_final_class,
        verbose=False
    )

    importance = pd.DataFrame({
        "Feature": FEATURES,
        "Importance": final_classifier.feature_importances_
    })

    importance = importance.sort_values(
        by="Importance",
        ascending=False
    )

    print("\n========== CLASSIFIER FEATURE IMPORTANCE ==========")
    print(importance.to_string(index=False))

    final_positive_train = final_train_data[
        final_train_data["units_sold"] > 0
    ]

    if final_positive_train.empty:
        raise ValueError(
            "No positive records available for final quantity model."
        )

    final_regressor = create_regressor()

    final_regressor.fit(
        final_positive_train[FEATURES],
        np.log1p(final_positive_train["units_sold"]),
        verbose=False
    )

    print("\nFinal models trained!")

    # ==========================================
    # 17. GENERATE FINAL TEST PREDICTIONS
    # ==========================================

    print("\nGenerating final test predictions...")

    test_probabilities = final_classifier.predict_proba(
        X_test
    )[:, 1]

    test_log_predictions = final_regressor.predict(
        X_test
    )

    test_quantities = np.maximum(
        np.expm1(test_log_predictions),
        0
    )

    expected_predictions = (
        test_probabilities * test_quantities
    )

    hard_predictions = np.where(
        test_probabilities >= best_mae_threshold,
        test_quantities,
        0
    )

    # ==========================================
    # 18. EVALUATE FINAL MODEL
    # ==========================================

    print("\n========== FINAL TEST RESULTS ==========")

    baseline_predictions = test_data["lag_7"].to_numpy()

    baseline_metrics = evaluate_forecast(
        "BASELINE - LAG 7",
        y_test.to_numpy(),
        baseline_predictions
    )

    expected_metrics = evaluate_forecast(
        "TWO-STAGE EXPECTED DEMAND",
        y_test.to_numpy(),
        expected_predictions
    )

    hard_metrics = evaluate_forecast(
        "TWO-STAGE HARD THRESHOLD",
        y_test.to_numpy(),
        hard_predictions
    )

    # ==========================================
    # 19. CLASSIFIER PERFORMANCE
    # ==========================================

    print("\n========== CLASSIFIER PERFORMANCE ==========")

    final_class_predictions = (
        test_probabilities >= best_f1_threshold
    ).astype(int)

    classifier_metrics = {
        "accuracy": round(
            float(accuracy_score(
                y_test_class,
                final_class_predictions
            )), 4
        ),
        "precision": round(
            float(precision_score(
                y_test_class,
                final_class_predictions,
                zero_division=0
            )), 4
        ),
        "recall": round(
            float(recall_score(
                y_test_class,
                final_class_predictions,
                zero_division=0
            )), 4
        ),
        "f1": round(
            float(f1_score(
                y_test_class,
                final_class_predictions,
                zero_division=0
            )), 4
        ),
        "roc_auc": (
            round(float(roc_auc_score(
                y_test_class,
                test_probabilities
            )), 4)
            if y_test_class.nunique() == 2
            else None
        )
    }

    print(classifier_metrics)

    # ==========================================
    # 20. PREPARE TRAINING RESULTS
    # ==========================================

    metrics = {
        "model_name": "Two-Stage XGBoost",
        "date_range": {
            "start": str(min_date.date()),
            "end": str(max_date.date())
        },
        "record_counts": {
            "sales_records": int(len(sales)),
            "products": int(sales["StockCode"].nunique()),
            "complete_daily_records": int(complete_daily_records),
            "feature_records": int(len(data)),
            "training": int(len(train_data)),
            "validation": int(len(validation_data)),
            "testing": int(len(test_data))
        },
        "forecast_metrics": {
            "baseline_lag_7": baseline_metrics,
            "expected_demand": expected_metrics,
            "hard_threshold": hard_metrics
        },
        "classifier_metrics": classifier_metrics,
        "thresholds": {
            "best_f1_threshold": float(best_f1_threshold),
            "best_mae_threshold": float(best_mae_threshold)
        },
        "feature_importance": [
            {
                "feature": str(row["Feature"]),
                "importance": float(row["Importance"])
            }
            for _, row in importance.iterrows()
        ]
    }

    # ==========================================
    # 21. SAVE MODELS TO PROVIDED DIRECTORY
    # ==========================================

    # The backend must provide a NEW staging directory.
    # Do not pass the currently active model directory.

    model_dir = Path(model_dir)
    model_dir.mkdir(parents=True, exist_ok=True)

    print("\nSaving trained models...")

    classifier_path = model_dir / "demand_classifier.json"

    regressor_path = (
        model_dir / "demand_quantity_regressor.json"
    )

    final_classifier.save_model(classifier_path)

    final_regressor.save_model(regressor_path)

    joblib.dump(
        category_mapping,
        model_dir / "product_categories.pkl"
    )

    threshold_settings = {
        "best_f1_threshold": float(best_f1_threshold),
        "best_mae_threshold": float(best_mae_threshold)
    }

    joblib.dump(
        threshold_settings,
        model_dir / "threshold_settings.pkl"
    )

    # Save training metrics
    with open(
        model_dir / "training_metrics.json",
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            metrics,
            file,
            indent=4
        )

    # Save test predictions for model diagnostics
    results = test_data[
        ["StockCode", "Date", "units_sold"]
    ].copy()

    results["sale_probability"] = test_probabilities

    results["predicted_quantity_if_sale"] = test_quantities

    results["predicted_demand"] = expected_predictions

    results["hard_threshold_demand"] = hard_predictions

    results.to_csv(
        model_dir / "test_predictions.csv",
        index=False
    )

    print("\nModels saved successfully!")
    print("Model directory:", model_dir)

    print("\n==========================================")
    print("MODEL TRAINING COMPLETED")
    print("==========================================")

    return metrics
