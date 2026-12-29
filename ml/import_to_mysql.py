
import os
import pandas as pd

from pathlib import Path
from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL


# 1. PROJECT PATHS

BASE_DIR = Path(__file__).resolve().parent.parent

CSV_PATH = ( BASE_DIR / "dataset"  / "proceeded"  / "daily_product_sales.csv")

ENV_PATH = BASE_DIR / "backend" / ".env"


# 2. LOAD DATABASE CREDENTIALS

load_dotenv(ENV_PATH)

DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = int(os.getenv("DB_PORT", "3306"))
DB_USER = os.getenv("DB_USER", "root")
DB_PASSWORD = os.getenv("DB_PASSWORD", "")
DB_NAME = os.getenv("DB_NAME", "retailmind")


# 3. CREATE MYSQL CONNECTION


connection_url = URL.create(
    drivername="mysql+pymysql",
    username=DB_USER,
    password=DB_PASSWORD,
    host=DB_HOST,
    port=DB_PORT,
    database=DB_NAME
)

engine = create_engine(
    connection_url,
    pool_pre_ping=True
)


# 4. LOAD PROCESSED CSV


print("Loading processed dataset...")

df = pd.read_csv(
    CSV_PATH,
    dtype={"StockCode": str}
)

df["Date"] = pd.to_datetime(df["Date"]).dt.date

print("Records loaded:", len(df))


# ==========================================
# 5. PREPARE PRODUCTS TABLE DATA
# ==========================================

print("\nPreparing products...")

products_df = (
    df.groupby("StockCode")["Description"]
    .agg(
        lambda x: (
            x.mode().iloc[0]
            if not x.mode().empty
            else x.iloc[0]
        )
    )
    .reset_index()
)

products_df.columns = ["stock_code", "description"]

print("Unique products:", len(products_df))


# ==========================================
# 6. PREPARE DAILY SALES DATA
# ==========================================

print("\nPreparing daily sales...")

# Aggregate again by product and date.
# This ensures one record per product per day.

sales_df = (
    df.groupby(["StockCode", "Date"])
    .agg(
        units_sold=("units_sold", "sum"),
        revenue=("revenue", "sum")
    )
    .reset_index()
)

sales_df["average_price"] = (
    sales_df["revenue"] / sales_df["units_sold"]
)

sales_df.columns = [
    "stock_code",
    "sale_date",
    "units_sold",
    "revenue",
    "average_price"
]

print("Daily sales records:", len(sales_df))


# ==========================================
# 7. TEST DATABASE CONNECTION
# ==========================================

print("\nConnecting to MySQL...")

with engine.connect() as connection:
    result = connection.execute(
        text("SELECT DATABASE()")
    )

    print("Connected database:", result.scalar())


# ==========================================
# 8. INSERT PRODUCTS
# ==========================================

product_sql = text("""
    INSERT INTO products (stock_code, description)
    VALUES (:stock_code, :description)
    ON DUPLICATE KEY UPDATE
        description = VALUES(description)
""")

sales_sql = text("""
    INSERT INTO daily_sales
    (
        stock_code,
        sale_date,
        units_sold,
        revenue,
        average_price
    )
    VALUES
    (
        :stock_code,
        :sale_date,
        :units_sold,
        :revenue,
        :average_price
    )
    ON DUPLICATE KEY UPDATE
        units_sold = VALUES(units_sold),
        revenue = VALUES(revenue),
        average_price = VALUES(average_price)
""")


# ==========================================
# 9. IMPORT DATA IN BATCHES
# ==========================================

BATCH_SIZE = 2000

print("\nImporting data into MySQL...")

try:

    with engine.begin() as connection:

        # Insert products
        product_records = products_df.to_dict("records")

        for start in range(0, len(product_records), BATCH_SIZE):

            batch = product_records[
                start:start + BATCH_SIZE
            ]

            connection.execute(product_sql, batch)

        print("Products imported successfully!")

        # Insert daily sales
        sales_records = sales_df.to_dict("records")

        for start in range(0, len(sales_records), BATCH_SIZE):

            batch = sales_records[
                start:start + BATCH_SIZE
            ]

            connection.execute(sales_sql, batch)

        print("Daily sales imported successfully!")

    print("\nDatabase import completed!")

except Exception as error:

    print("\nDatabase import failed!")
    print("Error:", error)

    raise

finally:

    engine.dispose()


# ==========================================
# 10. FINAL SUMMARY
# ==========================================

print("\n========== IMPORT SUMMARY ==========")

print("Products processed:", len(products_df))
print("Daily sales processed:", len(sales_df))

print("Database:", DB_NAME)

print("====================================")
