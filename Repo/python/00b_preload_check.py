"""Step 0B: Pre-load data validation on data/clean/*.csv."""

import sys
import pandas as pd


def main() -> int:
    print("Loading clean CSVs...")
    flights = pd.read_csv("data/clean/flights_clean.csv", low_memory=False)
    airlines = pd.read_csv("data/clean/airlines_clean.csv")
    airports = pd.read_csv("data/clean/airports_clean.csv")

    print(f"flights_clean.csv rows: {len(flights):,}, cols: {len(flights.columns)}")
    print(f"airlines_clean.csv rows: {len(airlines):,}")
    print(f"airports_clean.csv rows: {len(airports):,}")

    # 1. All 12 months present & row count per month
    months = sorted(flights["MONTH"].unique().tolist())
    print("\nRow count per month:")
    month_counts = flights["MONTH"].value_counts().sort_index()
    for m, cnt in month_counts.items():
        print(f"  Month {m:2d}: {cnt:,}")
    assert months == list(range(1, 13)), f"Expected months 1..12, got {months}"

    # 2. All origin and destination codes are exactly 3 uppercase letters
    origin_ok = flights["ORIGIN_AIRPORT"].astype(str).str.fullmatch(r"[A-Z]{3}").all()
    dest_ok = flights["DESTINATION_AIRPORT"].astype(str).str.fullmatch(r"[A-Z]{3}").all()
    assert origin_ok, "Found ORIGIN_AIRPORT not matching ^[A-Z]{3}$"
    assert dest_ok, "Found DESTINATION_AIRPORT not matching ^[A-Z]{3}$"
    print("\nAll ORIGIN_AIRPORT and DESTINATION_AIRPORT codes are 3 uppercase letters: PASS")

    # 3. Every airline code exists in airlines_clean.csv
    valid_airlines = set(airlines["IATA_CODE"].astype(str))
    flight_airlines = set(flights["AIRLINE"].astype(str))
    missing_airlines = flight_airlines - valid_airlines
    assert not missing_airlines, f"Missing airlines in airlines_clean.csv: {missing_airlines}"
    print("All AIRLINE codes exist in airlines_clean.csv: PASS")

    # 4. Every origin and destination code exists in airports_clean.csv
    valid_airports = set(airports["IATA_CODE"].astype(str))
    missing_origins = set(flights["ORIGIN_AIRPORT"].astype(str)) - valid_airports
    missing_dests = set(flights["DESTINATION_AIRPORT"].astype(str)) - valid_airports
    assert not missing_origins, f"Missing origins in airports_clean.csv: {missing_origins}"
    assert not missing_dests, f"Missing destinations in airports_clean.csv: {missing_dests}"
    print("All ORIGIN_AIRPORT and DESTINATION_AIRPORT codes exist in airports_clean.csv: PASS")

    # 5. Summary of nulls for schema design
    print("\nNull counts in flights_clean.csv (non-zero only):")
    nulls = flights.isna().sum()
    for col, n in nulls[nulls > 0].items():
        print(f"  {col}: {n:,}")

    print("\nAll Step 0B pre-load assertions PASSED.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
