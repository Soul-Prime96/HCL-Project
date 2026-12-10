

# import pandas as pd
# df = pd.read_csv(r"C:\Users\rg894\Downloads\HCL Project\HCL\HCL-Project\Repo\data\clean\flights_clean.csv")
# print(df.duplicated().sum())
# print(df[["ORIGIN_AIRPORT","DESTINATION_AIRPORT"]].isna().sum())
# print(df["ORIGIN_AIRPORT"].str.len().value_counts())

import os, oracledb
from dotenv import load_dotenv

load_dotenv()
conn = oracledb.connect(
    user=os.getenv("ORA_USER"),
    password=os.getenv("ORA_PASSWORD"),
    dsn=os.getenv("ORA_DSN"),
)
print("Connected, DB version:", conn.version)