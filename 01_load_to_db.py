import os
import pandas as pd
from sqlalchemy import create_engine, text

MYSQL_USER = os.getenv("MYSQL_USER", "root")
MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD", "")
MYSQL_HOST = os.getenv("MYSQL_HOST", "127.0.0.1")
MYSQL_PORT = os.getenv("MYSQL_PORT", "3306")
MYSQL_DB = "churn_db"

engine = create_engine(
    f"mysql+pymysql://{MYSQL_USER}:{MYSQL_PASSWORD}@{MYSQL_HOST}:{MYSQL_PORT}/{MYSQL_DB}"
)

file_path = "data/Telco_customer_churn.csv"
with open(file_path, "rb") as f:
    header = f.read(4)

if header[:2] == b"PK":
    df = pd.read_excel(file_path)
else:
    try:
        df = pd.read_csv(file_path, encoding="utf-8")
    except UnicodeDecodeError:
        df = pd.read_csv(file_path, encoding="cp1252")

df.columns = [c.strip().lower().replace(" ", "_") for c in df.columns]

if "customerid" in df.columns and "customer_id" not in df.columns:
    df = df.rename(columns={"customerid": "customer_id"})

print("Raw rows:", len(df))
print("Duplicate customer_id:", df["customer_id"].duplicated().sum())

df["total_charges"] = pd.to_numeric(df["total_charges"], errors="coerce")
df["monthly_charges"] = pd.to_numeric(df["monthly_charges"], errors="coerce")
df["tenure_months"] = pd.to_numeric(df["tenure_months"], errors="coerce").astype("Int64")

if "churn_value" not in df.columns and "churn_label" in df.columns:
    df["churn_value"] = df["churn_label"].str.strip().map({"Yes": 1, "No": 0})

print("Blank/null total_charges converted to NULL:", df["total_charges"].isna().sum())

customers = df[
    ["customer_id", "gender", "senior_citizen", "partner", "dependents", "city", "zip_code"]
].drop_duplicates(subset=["customer_id"])

subscriptions = df[
    [
        "customer_id",
        "tenure_months",
        "contract",
        "paperless_billing",
        "payment_method",
        "churn_value",
        "cltv",
    ]
].rename(columns={"contract": "contract_type"})

billing_services = df[
    [
        "customer_id",
        "internet_service",
        "online_security",
        "tech_support",
        "monthly_charges",
        "total_charges",
    ]
]

with engine.begin() as conn:
    conn.execute(text("SET FOREIGN_KEY_CHECKS = 0;"))
    conn.execute(text("TRUNCATE TABLE billing_services;"))
    conn.execute(text("TRUNCATE TABLE subscriptions;"))
    conn.execute(text("TRUNCATE TABLE customers;"))
    conn.execute(text("SET FOREIGN_KEY_CHECKS = 1;"))

    customers.to_sql("customers", con=conn, if_exists="append", index=False)
    subscriptions.to_sql("subscriptions", con=conn, if_exists="append", index=False)
    billing_services.to_sql("billing_services", con=conn, if_exists="append", index=False)

    for tbl in ["customers", "subscriptions", "billing_services"]:
        count = conn.execute(text(f"SELECT COUNT(*) FROM {tbl};")).scalar()
        print(f"Loaded {tbl}: {count} rows")
