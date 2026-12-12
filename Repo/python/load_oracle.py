"""Load data/clean/flights_clean.csv into Oracle (FLIGHTS table).

Expects:
  - the table already created by 01_create_flights.sql
  - a .env file (somewhere above this script) with ORA_USER, ORA_PASSWORD, ORA_DSN
Place this script in Repo/python/. Install once:  pip install oracledb python-dotenv pandas
"""
import os
import sys
from pathlib import Path

import oracledb
import pandas as pd
from dotenv import load_dotenv

load_dotenv()  # walks up from this file's folder to find .env

CSV = Path(__file__).resolve().parent.parent / "data" / "clean" / "flights_clean.csv"
BATCH = 50_000

COLS = [
    "YEAR", "MONTH", "DAY", "DAY_OF_WEEK", "AIRLINE", "FLIGHT_NUMBER",
    "TAIL_NUMBER", "ORIGIN_AIRPORT", "DESTINATION_AIRPORT",
    "SCHEDULED_DEPARTURE", "DEPARTURE_TIME", "DEPARTURE_DELAY", "TAXI_OUT",
    "WHEELS_OFF", "SCHEDULED_TIME", "ELAPSED_TIME", "AIR_TIME", "DISTANCE",
    "WHEELS_ON", "TAXI_IN", "SCHEDULED_ARRIVAL", "ARRIVAL_TIME",
    "ARRIVAL_DELAY", "DIVERTED", "CANCELLED", "CANCELLATION_REASON",
    "AIR_SYSTEM_DELAY", "SECURITY_DELAY", "AIRLINE_DELAY",
    "LATE_AIRCRAFT_DELAY", "WEATHER_DELAY", "FLIGHT_DATE", "MONTH_NAME",
    "IS_CANCELLED", "IS_DIVERTED", "IS_COMPLETED", "IS_ON_TIME",
    "CANCELLATION_REASON_DESC", "SCHEDULED_DEPARTURE_TS",
    "SCHEDULED_ARRIVAL_TS", "AIRPORT_UNMAPPED", "ROUTE",
]


def main() -> None:
    print("Reading:", CSV)
    # keep_default_na=False so only truly empty cells become NULL
    df = pd.read_csv(CSV, keep_default_na=False, na_values=[""])

    missing = set(COLS) - set(df.columns)
    extra = set(df.columns) - set(COLS)
    if missing or extra:
        sys.exit(f"Column mismatch. Missing: {missing}  Extra: {extra}")
    df = df[COLS]
    n_rows = len(df)
    print(f"{n_rows:,} rows read")

    # booleans -> 0/1  (IS_ON_TIME stays NULL for non-completed flights)
    for c in ["IS_CANCELLED", "IS_DIVERTED", "IS_COMPLETED", "AIRPORT_UNMAPPED"]:
        df[c] = df[c].astype(int)
    df["IS_ON_TIME"] = df["IS_ON_TIME"].map(
        {True: 1, False: 0, "True": 1, "False": 0}
    )

    # dates / timestamps
    df["FLIGHT_DATE"] = pd.to_datetime(df["FLIGHT_DATE"])
    df["SCHEDULED_DEPARTURE_TS"] = pd.to_datetime(df["SCHEDULED_DEPARTURE_TS"])
    df["SCHEDULED_ARRIVAL_TS"] = pd.to_datetime(df["SCHEDULED_ARRIVAL_TS"])

    # NaN / NaT -> None so Oracle stores NULL
    df = df.astype(object).where(df.notna(), None)

    insert_sql = (
        f"INSERT INTO flights ({', '.join(COLS)}) "
        f"VALUES ({', '.join(f':{i + 1}' for i in range(len(COLS)))})"
    )

    conn = oracledb.connect(
        user=os.environ["ORA_USER"],
        password=os.environ["ORA_PASSWORD"],
        dsn=os.environ["ORA_DSN"],
    )
    try:
        cur = conn.cursor()
        cur.execute("TRUNCATE TABLE flights")  # so re-runs never double-load

        for start in range(0, n_rows, BATCH):
            chunk = df.iloc[start:start + BATCH]
            cur.executemany(insert_sql, chunk.values.tolist())
            print(f"  inserted {min(start + BATCH, n_rows):,} / {n_rows:,}")

        cur.execute("SELECT COUNT(*) FROM flights")
        loaded = cur.fetchone()[0]
        if loaded != n_rows:
            conn.rollback()
            sys.exit(f"MISMATCH: CSV has {n_rows:,} rows, Oracle has {loaded:,}. Rolled back.")

        conn.commit()
        print(f"\nOK: {loaded:,} rows committed.\n")

        cur.execute("SELECT month, COUNT(*) FROM flights GROUP BY month ORDER BY month")
        print("month  rows")
        for month, cnt in cur.fetchall():
            print(f"{month:>5}  {cnt:,}")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
