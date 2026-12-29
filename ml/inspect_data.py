import pandas as pd

df = pd.read_excel("dataset/Online Retail.xlsx")

print("\n-- FIRST FIVE RECORDS ---")
print(df.head())

print("\n -- DATASET SHAPE ---")
print("Rows: ", df.shape[0])
print("Columns: ", df.shape[1])

print("\n ---DATASET INFORMATION ---")
print(df.info())

print("\n--- MISSING VALUES ---")
print(df.isnull().sum())

print("\n--- DUPLICATE RECORDS---")
print(df.duplicated().sum())

print("\n --- STATISTICAL SUMMARY---")
print(df.describe())

print("\n--- UNIQUE CUSTOMERS---")
print(df["CustomerID"].nunique())

df["InvoiceDate"] = pd.to_datetime(df["InvoiceDate"])

print("\n ---DATA RANGE---")
print("Start:", df["InvoiceDate"].min())

print("End", df["InvoiceDate"].max())

df["Revenue"] = df["Quantity"] * df["UnitPrice"]

print("\n--- TOTAL REVENUE ---")
print(df["Revenue"].sum())