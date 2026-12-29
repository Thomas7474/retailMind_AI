
import pandas as pd


# Required columns in uploaded CSV files
REQUIRED_COLUMNS = [
    "InvoiceNo",
    "StockCode",
    "Description",
    "Quantity",
    "InvoiceDate",
    "UnitPrice",
    "CustomerID",
    "Country"
]


def preprocess_uploaded_files(previous_file, latest_file):
    """
    Read two uploaded transaction-level CSV files,
    clean the data and convert it into daily product sales.

    Returns:
        pandas.DataFrame containing:
        Date, StockCode, Description, units_sold,
        revenue, average_price
    """

    # --------------------------------------------------
    # 1. Read uploaded CSV files
    # --------------------------------------------------

    try:
        previous_df = pd.read_csv(
            previous_file,
            encoding="latin1",
            low_memory=False
        )

        latest_df = pd.read_csv(
            latest_file,
            encoding="latin1",
            low_memory=False
        )

    except Exception as error:
        raise ValueError(
            f"Unable to read uploaded CSV files: {error}"
        )

    if previous_df.empty or latest_df.empty:
        raise ValueError(
            "One or both uploaded CSV files are empty."
        )

    # --------------------------------------------------
    # 2. Clean column names
    # --------------------------------------------------

    previous_df.columns = previous_df.columns.astype(str).str.strip()
    latest_df.columns = latest_df.columns.astype(str).str.strip()

    # Check both files independently
    for file_name, dataframe in [
        ("Previous year", previous_df),
        ("Latest year", latest_df)
    ]:

        missing_columns = [
            column for column in REQUIRED_COLUMNS
            if column not in dataframe.columns
        ]

        if missing_columns:
            raise ValueError(
                f"{file_name} dataset is missing columns: "
                f"{', '.join(missing_columns)}"
            )

    # --------------------------------------------------
    # 3. Combine both datasets
    # --------------------------------------------------

    df = pd.concat(
        [previous_df, latest_df],
        ignore_index=True
    )

    if df.empty:
        raise ValueError("No transaction records found.")

    # --------------------------------------------------
    # 4. Clean product information
    # --------------------------------------------------

    # Missing product codes cannot be used for forecasting
    df["StockCode"] = (
        df["StockCode"]
        .fillna("")
        .astype(str)
        .str.strip()
    )

    # Missing descriptions are allowed
    df["Description"] = (
        df["Description"]
        .fillna("Unknown Product")
        .astype(str)
        .str.strip()
    )

    df.loc[
        df["Description"] == "",
        "Description"
    ] = "Unknown Product"

    # --------------------------------------------------
    # 5. Convert numeric columns
    # --------------------------------------------------

    df["Quantity"] = pd.to_numeric(
        df["Quantity"],
        errors="coerce"
    )

    df["UnitPrice"] = pd.to_numeric(
        df["UnitPrice"],
        errors="coerce"
    )

    # --------------------------------------------------
    # 6. Convert transaction dates
    # --------------------------------------------------

    df["InvoiceDate"] = pd.to_datetime(
        df["InvoiceDate"],
        errors="coerce",
        dayfirst=True
    )

    # --------------------------------------------------
    # 7. Remove invalid records
    # --------------------------------------------------

    # Quantity, price and date are essential
    df = df.dropna(
        subset=[
            "Quantity",
            "UnitPrice",
            "InvoiceDate"
        ]
    )

    # Remove records without product identifiers
    df = df[
        df["StockCode"] != ""
    ]

    # Remove infinite or invalid numeric values
    df = df[
        df["Quantity"].apply(lambda x: pd.notna(x) and abs(x) != float("inf"))
        & df["UnitPrice"].apply(lambda x: pd.notna(x) and abs(x) != float("inf"))
    ]

    # --------------------------------------------------
    # 8. Remove cancelled invoices
    # --------------------------------------------------

    cancelled_invoices = (
        df["InvoiceNo"]
        .fillna("")
        .astype(str)
        .str.strip()
        .str.upper()
        .str.startswith("C")
    )

    df = df[~cancelled_invoices]

    # --------------------------------------------------
    # 9. Remove returns and invalid sales
    # --------------------------------------------------

    # Negative quantities represent returned products.
    # Zero quantities and non-positive prices are also excluded.
    df = df[
        (df["Quantity"] > 0) &
        (df["UnitPrice"] > 0)
    ]

    if df.empty:
        raise ValueError(
            "No valid sales transactions found after cleaning."
        )

    # --------------------------------------------------
    # 10. Calculate transaction revenue
    # --------------------------------------------------

    df["revenue"] = (
        df["Quantity"] * df["UnitPrice"]
    )

    # --------------------------------------------------
    # 11. Extract daily transaction date
    # --------------------------------------------------

    df["Date"] = (
        df["InvoiceDate"].dt.normalize()
    )

    # --------------------------------------------------
    # 12. Aggregate transactions by product and date
    # --------------------------------------------------

    daily_sales = (
        df.groupby(
            ["Date", "StockCode"],
            as_index=False
        )
        .agg(
            Description=(
                "Description",
                lambda values: (
                    values.mode().iloc[0]
                    if not values.mode().empty
                    else "Unknown Product"
                )
            ),
            units_sold=(
                "Quantity",
                "sum"
            ),
            revenue=(
                "revenue",
                "sum"
            )
        )
    )

    # --------------------------------------------------
    # 13. Calculate average selling price
    # --------------------------------------------------

    daily_sales["average_price"] = (
        daily_sales["revenue"] /
        daily_sales["units_sold"]
    )

    # --------------------------------------------------
    # 14. Final validation
    # --------------------------------------------------

    daily_sales = daily_sales.dropna(
        subset=[
            "Date",
            "StockCode",
            "units_sold",
            "revenue",
            "average_price"
        ]
    )

    if daily_sales.empty:
        raise ValueError(
            "Preprocessing produced no usable daily sales records."
        )

    # --------------------------------------------------
    # 15. Return processed dataset
    # --------------------------------------------------

    daily_sales = daily_sales[
        [
            "Date",
            "StockCode",
            "Description",
            "units_sold",
            "revenue",
            "average_price"
        ]
    ]

    daily_sales = daily_sales.sort_values(
        by=["StockCode", "Date"]
    ).reset_index(drop=True)

    return daily_sales
