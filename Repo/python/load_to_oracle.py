"""Load cleaned airline, airport, date, cancellation reason, and flight data into Oracle."""

import os
import sys
import time
from datetime import datetime
import oracledb
import pandas as pd
from dotenv import load_dotenv


BATCH_SIZE = 10_000


def run_sql_file(cur: oracledb.Cursor, filepath: str, ignore_ora_942: bool = False) -> None:
    """Execute semicolon-separated SQL statements from a file."""
    with open(filepath, "r", encoding="utf-8") as f:
        lines = [line for line in f if not line.strip().startswith("--")]
    sql_text = "\n".join(lines)
    statements = [s.strip() for s in sql_text.split(";") if s.strip()]
    for stmt in statements:
        try:
            cur.execute(stmt)
        except oracledb.DatabaseError as err:
            error_obj, = err.args
            if ignore_ora_942 and error_obj.code == 942:
                continue
            raise


def to_int_or_none(val) -> int | None:
    if pd.isna(val):
        return None
    return int(val)


def to_float_or_none(val) -> float | None:
    if pd.isna(val):
        return None
    return float(val)


def to_str_or_none(val) -> str | None:
    if pd.isna(val):
        return None
    s = str(val).strip()
    return s if s else None


def to_flag_or_none(val) -> int | None:
    if pd.isna(val):
        return None
    if isinstance(val, bool):
        return 1 if val else 0
    s = str(val).strip().lower()
    if s in ("true", "1", "1.0"):
        return 1
    if s in ("false", "0", "0.0"):
        return 0
    return None


def main() -> int:
    t0 = time.perf_counter()
    load_dotenv()
    user = os.getenv("ORA_USER")
    password = os.getenv("ORA_PASSWORD")
    dsn = os.getenv("ORA_DSN")

    if not user or not password or not dsn:
        print("ERROR: Missing ORA_USER, ORA_PASSWORD, or ORA_DSN in .env")
        return 1

    print("Reading cleaned CSV files...")
    airlines_df = pd.read_csv("data/clean/airlines_clean.csv")
    airports_df = pd.read_csv("data/clean/airports_clean.csv")
    flights_df = pd.read_csv("data/clean/flights_clean.csv", low_memory=False)

    try:
        with oracledb.connect(user=user, password=password, dsn=dsn) as conn:
            with conn.cursor() as cur:
                print("Running sql/00_drop_tables.sql...")
                run_sql_file(cur, "sql/00_drop_tables.sql", ignore_ora_942=True)

                print("Running sql/01_create_tables.sql...")
                run_sql_file(cur, "sql/01_create_tables.sql")
                conn.commit()

                # 1. Load DIM_AIRLINE
                airline_rows = [
                    (to_str_or_none(r.IATA_CODE), to_str_or_none(r.AIRLINE))
                    for r in airlines_df.itertuples(index=False)
                ]
                cur.executemany(
                    "INSERT INTO DIM_AIRLINE (AIRLINE_CODE, AIRLINE_NAME) VALUES (:1, :2)",
                    airline_rows,
                )
                conn.commit()
                print(f"Loaded DIM_AIRLINE: {len(airline_rows):,} rows")

                # 2. Load DIM_AIRPORT
                airport_rows = [
                    (
                        to_str_or_none(r.IATA_CODE),
                        to_str_or_none(r.AIRPORT),
                        to_str_or_none(r.CITY),
                        to_str_or_none(r.STATE),
                        to_str_or_none(r.COUNTRY),
                        to_float_or_none(r.LATITUDE),
                        to_float_or_none(r.LONGITUDE),
                    )
                    for r in airports_df.itertuples(index=False)
                ]
                cur.executemany(
                    """INSERT INTO DIM_AIRPORT
                       (AIRPORT_CODE, AIRPORT_NAME, CITY, STATE, COUNTRY, LATITUDE, LONGITUDE)
                       VALUES (:1, :2, :3, :4, :5, :6, :7)""",
                    airport_rows,
                )
                conn.commit()
                print(f"Loaded DIM_AIRPORT: {len(airport_rows):,} rows")

                # 3. Load DIM_CANCELLATION_REASON
                cancel_rows = [
                    ("A", "Airline/Carrier"),
                    ("B", "Weather"),
                    ("C", "National Air System"),
                    ("D", "Security"),
                ]
                cur.executemany(
                    "INSERT INTO DIM_CANCELLATION_REASON (REASON_CODE, DESCRIPTION) VALUES (:1, :2)",
                    cancel_rows,
                )
                conn.commit()
                print(f"Loaded DIM_CANCELLATION_REASON: {len(cancel_rows):,} rows")

                # 4. Load DIM_DATE from unique FLIGHT_DATE values in flights_clean.csv
                unique_dates = pd.to_datetime(flights_df["FLIGHT_DATE"].dropna().unique())
                unique_dates = sorted(unique_dates)
                date_rows = []
                for dt in unique_dates:
                    py_dt = dt.to_pydatetime()
                    date_key = int(py_dt.strftime("%Y%m%d"))
                    dow = py_dt.isoweekday()  # 1=Mon .. 7=Sun
                    is_weekend = 1 if dow in (6, 7) else 0
                    quarter = (py_dt.month - 1) // 3 + 1
                    date_rows.append(
                        (
                            date_key,
                            py_dt.date(),
                            py_dt.year,
                            py_dt.month,
                            py_dt.strftime("%B"),
                            py_dt.day,
                            dow,
                            py_dt.strftime("%A"),
                            is_weekend,
                            quarter,
                        )
                    )
                cur.executemany(
                    """INSERT INTO DIM_DATE
                       (DATE_KEY, FLIGHT_DATE, YEAR_NUM, MONTH_NUM, MONTH_NAME,
                        DAY_OF_MONTH, DAY_OF_WEEK, DAY_NAME, IS_WEEKEND, QUARTER_NUM)
                       VALUES (:1, :2, :3, :4, :5, :6, :7, :8, :9, :10)""",
                    date_rows,
                )
                conn.commit()
                print(f"Loaded DIM_DATE: {len(date_rows):,} rows")

                # 5. Load FACT_FLIGHTS in batches of 10,000
                print("Preparing FACT_FLIGHTS rows...")
                flights_df["DATE_KEY"] = (
                    pd.to_datetime(flights_df["FLIGHT_DATE"]).dt.strftime("%Y%m%d").astype(int)
                )
                sched_dep_ts = pd.to_datetime(flights_df["SCHEDULED_DEPARTURE_TS"]).dt.to_pydatetime()
                sched_arr_ts = pd.to_datetime(flights_df["SCHEDULED_ARRIVAL_TS"]).dt.to_pydatetime()

                insert_sql = """
                    INSERT INTO FACT_FLIGHTS (
                        DATE_KEY, AIRLINE_CODE, ORIGIN_AIRPORT, DESTINATION_AIRPORT,
                        CANCELLATION_REASON, FLIGHT_NUMBER, TAIL_NUMBER,
                        SCHEDULED_DEPARTURE_TS, SCHEDULED_ARRIVAL_TS,
                        SCHEDULED_DEPARTURE, DEPARTURE_TIME, WHEELS_OFF, WHEELS_ON,
                        SCHEDULED_ARRIVAL, ARRIVAL_TIME,
                        DEPARTURE_DELAY, ARRIVAL_DELAY, TAXI_OUT, TAXI_IN, AIR_TIME,
                        SCHEDULED_TIME, ELAPSED_TIME, DISTANCE,
                        AIR_SYSTEM_DELAY, SECURITY_DELAY, AIRLINE_DELAY,
                        LATE_AIRCRAFT_DELAY, WEATHER_DELAY,
                        IS_CANCELLED, IS_DIVERTED, IS_COMPLETED, IS_ON_TIME
                    ) VALUES (
                        :1, :2, :3, :4, :5, :6, :7, :8, :9, :10,
                        :11, :12, :13, :14, :15, :16, :17, :18, :19, :20,
                        :21, :22, :23, :24, :25, :26, :27, :28, :29, :30,
                        :31, :32
                    )
                """

                total_rows = len(flights_df)
                batch = []
                loaded = 0

                for idx, r in enumerate(flights_df.itertuples(index=False)):
                    batch.append(
                        (
                            int(r.DATE_KEY),
                            to_str_or_none(r.AIRLINE),
                            to_str_or_none(r.ORIGIN_AIRPORT),
                            to_str_or_none(r.DESTINATION_AIRPORT),
                            to_str_or_none(r.CANCELLATION_REASON),
                            int(r.FLIGHT_NUMBER),
                            to_str_or_none(r.TAIL_NUMBER),
                            sched_dep_ts[idx],
                            sched_arr_ts[idx],
                            to_str_or_none(r.SCHEDULED_DEPARTURE),
                            to_str_or_none(r.DEPARTURE_TIME),
                            to_str_or_none(r.WHEELS_OFF),
                            to_str_or_none(r.WHEELS_ON),
                            to_str_or_none(r.SCHEDULED_ARRIVAL),
                            to_str_or_none(r.ARRIVAL_TIME),
                            to_int_or_none(r.DEPARTURE_DELAY),
                            to_int_or_none(r.ARRIVAL_DELAY),
                            to_int_or_none(r.TAXI_OUT),
                            to_int_or_none(r.TAXI_IN),
                            to_int_or_none(r.AIR_TIME),
                            int(r.SCHEDULED_TIME),
                            to_int_or_none(r.ELAPSED_TIME),
                            int(r.DISTANCE),
                            to_int_or_none(r.AIR_SYSTEM_DELAY),
                            to_int_or_none(r.SECURITY_DELAY),
                            to_int_or_none(r.AIRLINE_DELAY),
                            to_int_or_none(r.LATE_AIRCRAFT_DELAY),
                            to_int_or_none(r.WEATHER_DELAY),
                            to_flag_or_none(r.IS_CANCELLED),
                            to_flag_or_none(r.IS_DIVERTED),
                            to_flag_or_none(r.IS_COMPLETED),
                            to_flag_or_none(r.IS_ON_TIME),
                        )
                    )
                    if len(batch) >= BATCH_SIZE:
                        cur.executemany(insert_sql, batch)
                        conn.commit()
                        loaded += len(batch)
                        batch.clear()
                        print(f"  FACT_FLIGHTS: {loaded:,} / {total_rows:,} ({loaded * 100 / total_rows:.1f}%)")

                if batch:
                    cur.executemany(insert_sql, batch)
                    conn.commit()
                    loaded += len(batch)
                    batch.clear()
                    print(f"  FACT_FLIGHTS: {loaded:,} / {total_rows:,} (100.0%)")

                # 6. Create indexes after bulk load
                print("Running sql/02_indexes.sql...")
                run_sql_file(cur, "sql/02_indexes.sql")
                conn.commit()

        elapsed = time.perf_counter() - t0
        print(f"\nLoad completed successfully in {elapsed:.1f} seconds.")
        return 0
    except oracledb.Error as err:
        print(f"ORACLE ERROR during load: {err}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
