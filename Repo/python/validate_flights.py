"""Validate cleaned flight dataset against Phase 1 data quality rules."""

from pathlib import Path
import sys
import pandas as pd


CLEAN_FILE = Path("data/clean/flights_clean.csv")

TIME_COLS = [
    "SCHEDULED_DEPARTURE",
    "DEPARTURE_TIME",
    "WHEELS_OFF",
    "WHEELS_ON",
    "SCHEDULED_ARRIVAL",
    "ARRIVAL_TIME",
]


def run_check(name: str, passed: bool, detail: str = "") -> bool:
    status = "PASS" if passed else "FAIL"
    msg = f"[{status}] {name}"
    if detail:
        msg += f" — {detail}"
    print(msg)
    return passed


def main() -> int:
    df = pd.read_csv(CLEAN_FILE, low_memory=False)
    print(f"Loaded {CLEAN_FILE} ({len(df):,} rows)\n")

    results: list[bool] = []

    # 1. No cancelled flight has ARRIVAL_DELAY converted to 0 (all null)
    cancelled = df[df["IS_CANCELLED"] == True]
    non_null_cancel_arr = int(cancelled["ARRIVAL_DELAY"].notna().sum())
    results.append(
        run_check(
            "Cancelled flights ARRIVAL_DELAY remain null",
            non_null_cancel_arr == 0,
            f"non-null ARRIVAL_DELAY on cancelled={non_null_cancel_arr}",
        )
    )

    # 2. Negative delays still present
    neg_dep = int((df["DEPARTURE_DELAY"] < 0).sum())
    neg_arr = int((df["ARRIVAL_DELAY"] < 0).sum())
    results.append(
        run_check(
            "Negative delays preserved",
            neg_dep > 0 and neg_arr > 0,
            f"neg_dep={neg_dep:,}, neg_arr={neg_arr:,}",
        )
    )

    # 3. Cancelled rows still present
    cancel_count = int((df["IS_CANCELLED"] == True).sum())
    results.append(
        run_check(
            "Cancelled rows retained",
            cancel_count > 0,
            f"cancelled_rows={cancel_count:,}",
        )
    )

    # 4. Overnight arrivals have arrival timestamp after departure timestamp
    dep_ts = pd.to_datetime(df["SCHEDULED_DEPARTURE_TS"], errors="coerce")
    arr_ts = pd.to_datetime(df["SCHEDULED_ARRIVAL_TS"], errors="coerce")
    both_valid = dep_ts.notna() & arr_ts.notna()
    bad_ts = int((arr_ts[both_valid] < dep_ts[both_valid]).sum())
    results.append(
        run_check(
            "Overnight scheduled arrival timestamp not before departure timestamp",
            bad_ts == 0,
            f"rows with arr_ts < dep_ts={bad_ts}",
        )
    )

    # 5. No 2400 left in time columns
    count_2400 = 0
    for col in TIME_COLS:
        count_2400 += int(df[col].astype(str).str.contains("2400", na=False).sum())
    results.append(
        run_check(
            "No '2400' left in time columns",
            count_2400 == 0,
            f"occurrences={count_2400}",
        )
    )

    # 6. No duplicate rows
    dup_count = int(df.duplicated().sum())
    results.append(
        run_check(
            "No duplicate rows",
            dup_count == 0,
            f"duplicates={dup_count}",
        )
    )

    # 7. IS_COMPLETED logic correct
    expected_completed = (~df["IS_CANCELLED"].astype(bool)) & (~df["IS_DIVERTED"].astype(bool))
    mismatch = int((df["IS_COMPLETED"].astype(bool) != expected_completed).sum())
    results.append(
        run_check(
            "IS_COMPLETED logic correct",
            mismatch == 0,
            f"mismatches={mismatch}",
        )
    )

    # 8. All 12 months present in flights_clean.csv
    months_present = sorted(df["MONTH"].dropna().unique().tolist())
    results.append(
        run_check(
            "All 12 months present",
            months_present == list(range(1, 13)),
            f"months={months_present}",
        )
    )

    # 9. Every month's row count is between 6% and 11% of total
    total_rows = len(df)
    month_counts = df["MONTH"].value_counts().sort_index()
    month_pcts = month_counts / total_rows * 100.0
    out_of_range = month_pcts[(month_pcts < 6.0) | (month_pcts > 11.0)]
    results.append(
        run_check(
            "Every month between 6% and 11% of total",
            out_of_range.empty,
            f"min={month_pcts.min():.2f}%, max={month_pcts.max():.2f}%",
        )
    )
    if not out_of_range.empty:
        print("  Out-of-range months:")
        for m, pct in out_of_range.items():
            print(f"    Month {m}: {month_counts[m]:,} ({pct:.2f}%)")

    # 10. Every ORIGIN_AIRPORT and DESTINATION_AIRPORT is 3 uppercase letters and in airports_clean.csv
    airports_clean = pd.read_csv("data/clean/airports_clean.csv", dtype="string")
    valid_iata = set(airports_clean["IATA_CODE"].dropna().unique())
    orig_ok = df["ORIGIN_AIRPORT"].astype(str).str.match(r"^[A-Z]{3}$").all() and set(
        df["ORIGIN_AIRPORT"].unique()
    ).issubset(valid_iata)
    dest_ok = df["DESTINATION_AIRPORT"].astype(str).str.match(r"^[A-Z]{3}$").all() and set(
        df["DESTINATION_AIRPORT"].unique()
    ).issubset(valid_iata)
    results.append(
        run_check(
            "All ORIGIN/DESTINATION are 3 uppercase letters in airports_clean.csv",
            orig_ok and dest_ok,
            f"orig_ok={orig_ok}, dest_ok={dest_ok}",
        )
    )

    # 11. Unmapped rows under 1% of sample, and list unmapped airports
    unmapped_df = pd.read_csv(
        "data/clean/flights_unmapped_airports.csv",
        usecols=["ORIGIN_AIRPORT", "DESTINATION_AIRPORT"],
        dtype="string",
    )
    unmapped_rows = len(unmapped_df)
    sample_total = total_rows + unmapped_rows
    unmapped_pct = (unmapped_rows / sample_total) * 100.0 if sample_total > 0 else 0.0
    unmapped_codes = pd.concat(
        [unmapped_df["ORIGIN_AIRPORT"], unmapped_df["DESTINATION_AIRPORT"]],
        ignore_index=True,
    )
    unmapped_counts = unmapped_codes[~unmapped_codes.isin(valid_iata)].value_counts()
    results.append(
        run_check(
            "Unmapped rows under 1% of sample",
            unmapped_pct < 1.0,
            f"unmapped={unmapped_rows:,} / {sample_total:,} ({unmapped_pct:.4f}%)",
        )
    )
    print("  Leftover unmapped airport IDs:")
    for code, cnt in unmapped_counts.items():
        print(f"    {code}: {cnt:,} appearances")

    # 12. All 14 airlines present
    airlines_clean = pd.read_csv("data/clean/airlines_clean.csv", dtype="string")
    expected_airlines = set(airlines_clean["IATA_CODE"].dropna().unique())
    actual_airlines = set(df["AIRLINE"].dropna().unique())
    results.append(
        run_check(
            "All 14 airlines present",
            len(actual_airlines) == 14 and actual_airlines == expected_airlines,
            f"count={len(actual_airlines)}",
        )
    )

    # 13. Report cancelled rows with non-null delay values (do not fail) & cancellation rate per month
    non_null_cancel_dep = int(cancelled["DEPARTURE_DELAY"].notna().sum())
    print(
        f"\n[INFO] Cancelled rows with non-null DEPARTURE_DELAY: {non_null_cancel_dep:,}, "
        f"ARRIVAL_DELAY: {non_null_cancel_arr:,}"
    )

    overall_cancel_rate = (df["IS_CANCELLED"].mean()) * 100.0
    print(f"\nCancellation Rate per Month (Overall: {overall_cancel_rate:.2f}%):")
    print(f"  {'Month':>5} | {'Rows':>8} | {'Cancelled':>9} | {'Rate (%)':>8}")
    print(f"  {'-'*5}-+-{'-'*8}-+-{'-'*9}-+-{'-'*8}")
    for m in sorted(df["MONTH"].unique()):
        m_sub = df[df["MONTH"] == m]
        m_rows = len(m_sub)
        m_canc = int(m_sub["IS_CANCELLED"].sum())
        m_rate = (m_canc / m_rows) * 100.0
        print(f"  {m:>5} | {m_rows:>8,} | {m_canc:>9,} | {m_rate:>7.2f}%")

    all_passed = all(results)
    print(f"\nOverall: {'ALL CHECKS PASSED' if all_passed else 'SOME CHECKS FAILED'}")
    return 0 if all_passed else 1


if __name__ == "__main__":
    sys.exit(main())
