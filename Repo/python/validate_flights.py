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

    all_passed = all(results)
    print(f"\nOverall: {'ALL CHECKS PASSED' if all_passed else 'SOME CHECKS FAILED'}")
    return 0 if all_passed else 1


if __name__ == "__main__":
    sys.exit(main())
