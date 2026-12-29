import pandas as pd

from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent

file_path = BASE_DIR/ "dataset" / "online Retail.xlsx"

df = pd.read_excel(file_path)

print("Original dataset: ", df.shape)


# for handling missing descriptions

df["Decription"] = df["Description"].fillna("unknown Product")

# to remove duplicate transactions

df = df.drop_duplicates()

# to remove cancelled transactions

df = df[
    ~df["InvoiceNo"].astype(str).str.startswith("C")
]

# to remove invalid quantities

df = df[df["Quantity"]>0]

# remove invalid prices

df = df[df["UnitPrice"]>0]

# to convert invoice date

df["InvoiceDate"] = pd.to_datetime(df["InvoiceDate"])

# to extract calendar date

df["Date"] = df["InvoiceDate"].dt.date

#to calculate revenue

df["Revenue"] = df["Quantity"] * df["UnitPrice"]

# aggregate daily product sale

daily_sales = (

    df.groupby(["Date", "StockCode", "Description"]).agg(
        units_sold = ("Quantity", "sum"),
        revenue = ("Revenue", "sum"),
        average_price = ("UnitPrice", "mean")
    ).reset_index()
)

# to sort records

daily_sales = daily_sales.sort_values(by=["StockCode", "Date"])

# save proceeded dataset

output_dir = BASE_DIR / "dataset" / "proceeded"
output_dir.mkdir(parents=True, exist_ok=True)

output_file = output_dir / "daily_product_sales.csv"

daily_sales.to_csv(output_file, index=False)

print("\nPreprocessing completed!")
print("Cleaned transactions: ", len(df))
print("Daily product records: ", len(daily_sales))
print("Unique products: ", daily_sales["StockCode"].nunique())
print("Date range: ", daily_sales["Date"].min(), "to", daily_sales["Date"].max())
print("Saved to: ", output_file)

print("\nFirst five processed records:")
print(daily_sales.head())