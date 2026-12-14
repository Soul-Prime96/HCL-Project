"""Step 0: Schema and sanity check for raw flight delay datasets."""

from pathlib import Path
import sys
import numpy as np
import pandas as pd


RAW_DIR = Path("data/raw")

EXPECTED_FLIGHTS_COLS = [
    "YEAR",
    "MONTH",
    "DAY",
    "DAY_OF_WEEK",
    "AIRLINE",
    "FLIGHT_NUMBER",
    "TAIL_NUMBER",
    "ORIGIN_AIRPORT",
    "DESTINATION_AIRPORT",
    "SCHEDULED_DEPARTURE",
    "DEPARTURE_TIME",
    "DEPARTURE_DELAY",
    "TAXI_OUT",
    "WHEELS_OFF",
    "SCHEDULED_TIME",
    "ELAPSED_TIME",
    "AIR_TIME",
    "DISTANCE",
    "WHEELS_ON",
    "TAXI_IN",
    "SCHEDULED_ARRIVAL",
    "ARRIVAL_TIME",
    "ARRIVAL_DELAY",
    "DIVERTED",
    "CANCELLED",
    "CANCELLATION_REASON",
    "AIR_SYSTEM_DELAY",
    "SECURITY_DELAY",
    "AIRLINE_DELAY",
    "LATE_AIRCRAFT_DELAY",
    "WEATHER_DELAY",
]

EXPECTED_AIRLINES_COLS = ["IATA_CODE", "AIRLINE"]
EXPECTED_AIRPORTS_COLS = [
    "IATA_CODE",
    "AIRPORT",
    "CITY",
    "STATE",
    "COUNTRY",
    "LATITUDE",
    "LONGITUDE",
]

DELAY_CAUSE_COLS = [
    "AIR_SYSTEM_DELAY",
    "SECURITY_DELAY",
    "AIRLINE_DELAY",
    "LATE_AIRCRAFT_DELAY",
    "WEATHER_DELAY",
]


def inspect_file(name: str, path: Path, expected_cols: list[str]) -> pd.DataFrame:
    """Load a CSV file and print its schema, row count, and column diff."""
    print(f"\n{'=' * 60}")
    print(f"FILE: {name} ({path})")
    print(f"{'=' * 60}")

    df = pd.read_csv(path, low_memory=False)
    print(f"Row count: {len(df):,}")
    print("\nColumns and dtypes:")
    for col, dtype in df.dtypes.items():
        print(f"  {col:<25} {dtype}")

    actual_set = set(df.columns)
    expected_set = set(expected_cols)
    missing = [c for c in expected_cols if c not in actual_set]
    extra = [c for c in df.columns if c not in expected_set]

    print(f"\nMissing expected columns: {missing if missing else 'None'}")
    print(f"Unexpected extra columns: {extra if extra else 'None'}")
    return df


def main() -> int:
    """Run schema and sanity checks on all three raw CSV files."""
    airlines = inspect_file(
        "airlines.csv", RAW_DIR / "airlines.csv", EXPECTED_AIRLINES_COLS
    )
    airports = inspect_file(
        "airports.csv", RAW_DIR / "airports.csv", EXPECTED_AIRPORTS_COLS
    )
    flights = inspect_file(
        "flights.csv", RAW_DIR / "flights.csv", EXPECTED_FLIGHTS_COLS
    )

    missing_flights = [c for c in EXPECTED_FLIGHTS_COLS if c not in flights.columns]
    if missing_flights:
        print(f"\nSTOP CONDITION TRIGGERED: Missing flights.csv columns: {missing_flights}")
        return 1

    print(f"\n{'=' * 60}")
    print("FLIGHTS SANITY CHECKS")
    print(f"{'=' * 60}")

    # 3. Months present and YEAR values
    print("\nYEAR values:")
    print(flights["YEAR"].value_counts(dropna=False).sort_index().to_string())

    print("\nMONTH value counts:")
    month_counts = flights["MONTH"].value_counts(dropna=False).sort_index()
    print(month_counts.to_string())

    # 4. Counts of CANCELLED = 1 and DIVERTED = 1
    cancelled_count = int((flights["CANCELLED"] == 1).sum())
    diverted_count = int((flights["DIVERTED"] == 1).sum())
    print(f"\nCANCELLED == 1 count: {cancelled_count:,}")
    print(f"DIVERTED == 1 count:  {diverted_count:,}")

    # 5. Min, max, 99.9th percentile of DEPARTURE_DELAY and ARRIVAL_DELAY
    for col in ["DEPARTURE_DELAY", "ARRIVAL_DELAY"]:
        s = flights[col].dropna()
        c_min = s.min()
        c_max = s.max()
        c_p999 = np.percentile(s, 99.9)
        print(f"\n{col}:")
        print(f"  min:    {c_min}")
        print(f"  max:    {c_max}")
        print(f"  99.9th: {c_p999:.2f}")
        if col == "ARRIVAL_DELAY":
            at_max = int((s == c_max).sum())
            print(f"  rows at max ARRIVAL_DELAY ({c_max}): {at_max}")

    # 6. Count of non-null values in each of the five delay cause columns
    print("\nNon-null counts in delay cause columns:")
    for col in DELAY_CAUSE_COLS:
        print(f"  {col:<22} {int(flights[col].notna().sum()):,}")

    # Evaluate stop conditions
    stop_reasons = []
    if flights["MONTH"].nunique(dropna=True) <= 1:
        stop_reasons.append("Only one month (or fewer) is present in MONTH.")
    if cancelled_count == 0:
        stop_reasons.append("CANCELLED is never 1.")
    arr_s = flights["ARRIVAL_DELAY"].dropna()
    arr_max = arr_s.max()
    at_max = int((arr_s == arr_max).sum())
    if at_max > 10:
        stop_reasons.append(
            f"ARRIVAL_DELAY appears artificially capped ({at_max} rows at max={arr_max})."
        )

    if stop_reasons:
        print("\nSTOP CONDITION TRIGGERED:")
        for r in stop_reasons:
            print(f"  - {r}")
        return 1

    print("\nALL SANITY CHECKS PASSED. Safe to proceed to cleaning.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
