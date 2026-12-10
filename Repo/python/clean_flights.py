"""Phase 1: Clean and prepare 2015 US DOT flight delays dataset."""

from pathlib import Path
import numpy as np
import pandas as pd

# ==============================================================================
# CONFIG
# ==============================================================================
SAMPLE_FRACTION = 0.15  # 1.0 means full data
MIN_FLIGHTS_PER_ROUTE = 100  # Used only in the validation summary here
ON_TIME_THRESHOLD_MIN = 15
RANDOM_STATE = 42

RAW_DIR = Path("data/raw")
CLEAN_DIR = Path("data/clean")
DOCS_DIR = Path("docs")

FLIGHTS_DTYPES = {
    "YEAR": "int16",
    "MONTH": "int8",
    "DAY": "int8",
    "DAY_OF_WEEK": "int8",
    "AIRLINE": "string",
    "FLIGHT_NUMBER": "int32",
    "TAIL_NUMBER": "string",
    "ORIGIN_AIRPORT": "string",
    "DESTINATION_AIRPORT": "string",
    "SCHEDULED_DEPARTURE": "float64",
    "DEPARTURE_TIME": "float64",
    "DEPARTURE_DELAY": "float64",
    "TAXI_OUT": "float64",
    "WHEELS_OFF": "float64",
    "SCHEDULED_TIME": "float64",
    "ELAPSED_TIME": "float64",
    "AIR_TIME": "float64",
    "DISTANCE": "int32",
    "WHEELS_ON": "float64",
    "TAXI_IN": "float64",
    "SCHEDULED_ARRIVAL": "float64",
    "ARRIVAL_TIME": "float64",
    "ARRIVAL_DELAY": "float64",
    "DIVERTED": "int8",
    "CANCELLED": "int8",
    "CANCELLATION_REASON": "string",
    "AIR_SYSTEM_DELAY": "float64",
    "SECURITY_DELAY": "float64",
    "AIRLINE_DELAY": "float64",
    "LATE_AIRCRAFT_DELAY": "float64",
    "WEATHER_DELAY": "float64",
}

TIME_COLS = [
    "SCHEDULED_DEPARTURE",
    "DEPARTURE_TIME",
    "WHEELS_OFF",
    "WHEELS_ON",
    "SCHEDULED_ARRIVAL",
    "ARRIVAL_TIME",
]

DELAY_CAUSE_COLS = [
    "AIR_SYSTEM_DELAY",
    "SECURITY_DELAY",
    "AIRLINE_DELAY",
    "LATE_AIRCRAFT_DELAY",
    "WEATHER_DELAY",
]

CANCELLATION_MAP = {
    "A": "Airline/Carrier",
    "B": "Weather",
    "C": "National Air System",
    "D": "Security",
}


def hhmm_to_minutes(series: pd.Series) -> pd.Series:
    """Convert HHMM float/int series to minutes since midnight (2400 -> 1440)."""
    s = series.dropna().astype("int64")
    hours = s // 100
    mins = s % 100
    out = pd.Series(np.nan, index=series.index, dtype="float64")
    out.loc[s.index] = (hours * 60 + mins).astype("float64")
    return out


def hhmm_to_str(series: pd.Series) -> pd.Series:
    """Convert HHMM float/int series to 'HH:MM' string, mapping 2400 to '00:00'."""
    out = pd.Series(pd.NA, index=series.index, dtype="string")
    valid = series.dropna()
    if valid.empty:
        return out
    vals = valid.astype("int64")
    vals = vals.where(vals != 2400, 0)
    hours = (vals // 100).astype("int64").astype(str).str.zfill(2)
    mins = (vals % 100).astype("int64").astype(str).str.zfill(2)
    out.loc[valid.index] = hours + ":" + mins
    return out


def build_timestamp(base_date: pd.Series, hhmm_series: pd.Series) -> pd.Series:
    """Build datetime from FLIGHT_DATE and HHMM series, rolling 2400 to next day 00:00."""
    out = pd.Series(pd.NaT, index=base_date.index, dtype="datetime64[ns]")
    valid = hhmm_series.dropna()
    if valid.empty:
        return out
    vals = valid.astype("int64")
    is_2400 = vals == 2400
    vals_adj = vals.where(~is_2400, 0)
    hours = vals_adj // 100
    mins = vals_adj % 100
    ts = base_date.loc[valid.index] + pd.to_timedelta(hours, unit="h") + pd.to_timedelta(mins, unit="m")
    ts = ts + pd.to_timedelta(is_2400.astype("int64"), unit="D")
    out.loc[valid.index] = ts
    return out


def main() -> None:
    CLEAN_DIR.mkdir(parents=True, exist_ok=True)
    DOCS_DIR.mkdir(parents=True, exist_ok=True)

    cleaning_log: list[dict[str, object]] = []

    def log_step(step: str, before: int, after: int, reason: str) -> None:
        cleaning_log.append(
            {
                "step": step,
                "rows_before": int(before),
                "rows_after": int(after),
                "reason": reason,
            }
        )
        print(f"[{step}] {before:,} -> {after:,} | {reason}")

    # 1. Load reference tables
    airlines = pd.read_csv(
        RAW_DIR / "airlines.csv",
        dtype={"IATA_CODE": "string", "AIRLINE": "string"},
    )
    airports = pd.read_csv(
        RAW_DIR / "airports.csv",
        dtype={
            "IATA_CODE": "string",
            "AIRPORT": "string",
            "CITY": "string",
            "STATE": "string",
            "COUNTRY": "string",
            "LATITUDE": "float64",
            "LONGITUDE": "float64",
        },
    )

    # 2. Load flights with explicit dtypes
    print("Loading data/raw/flights.csv...")
    flights = pd.read_csv(RAW_DIR / "flights.csv", dtype=FLIGHTS_DTYPES)
    raw_rows = len(flights)
    log_step("01_load_raw", raw_rows, raw_rows, "Loaded raw flights.csv with explicit dtypes")

    # 3. Stratified sampling by MONTH right after loading
    if SAMPLE_FRACTION < 1.0:
        before = len(flights)
        flights = (
            flights.groupby("MONTH", group_keys=False)
            .apply(lambda g: g.sample(frac=SAMPLE_FRACTION, random_state=RANDOM_STATE), include_groups=False)
            if False
            else flights.groupby("MONTH", group_keys=False).sample(
                frac=SAMPLE_FRACTION, random_state=RANDOM_STATE
            )
        ).reset_index(drop=True)
        log_step(
            "02_stratified_sample",
            before,
            len(flights),
            f"Stratified sample by MONTH (frac={SAMPLE_FRACTION}, random_state={RANDOM_STATE})",
        )
    else:
        log_step(
            "02_stratified_sample",
            len(flights),
            len(flights),
            f"Full dataset retained (SAMPLE_FRACTION={SAMPLE_FRACTION})",
        )

    # Nulls before cleaning
    nulls_before = flights.isna().sum().to_dict()

    # 4. Check duplicates
    dup_count = int(flights.duplicated().sum())
    if dup_count > 0:
        before = len(flights)
        flights = flights.drop_duplicates().reset_index(drop=True)
        log_step("03_drop_duplicates", before, len(flights), f"Removed {dup_count} exact duplicate rows")
    else:
        log_step("03_drop_duplicates", len(flights), len(flights), "No exact duplicate rows found")

    # 5. Check impossible values (negative DISTANCE, month not in 1-12, invalid day for month)
    neg_distance_count = int((flights["DISTANCE"] < 0).sum())
    invalid_month_count = int((~flights["MONTH"].between(1, 12)).sum())
    parsed_dates = pd.to_datetime(
        flights[["YEAR", "MONTH", "DAY"]], errors="coerce"
    )
    invalid_date_count = int(parsed_dates.isna().sum())

    if invalid_date_count > 0 or invalid_month_count > 0 or neg_distance_count > 0:
        before = len(flights)
        valid_mask = (
            (flights["DISTANCE"] >= 0)
            & flights["MONTH"].between(1, 12)
            & parsed_dates.notna()
        )
        flights = flights.loc[valid_mask].reset_index(drop=True)
        parsed_dates = parsed_dates.loc[valid_mask].reset_index(drop=True)
        log_step(
            "04_impossible_values",
            before,
            len(flights),
            f"Removed rows with neg_distance={neg_distance_count}, invalid_month={invalid_month_count}, invalid_date={invalid_date_count}",
        )
    else:
        log_step(
            "04_impossible_values",
            len(flights),
            len(flights),
            "No negative DISTANCE, invalid MONTH, or invalid calendar dates found",
        )

    # 6. Derived date & boolean flags
    flights["FLIGHT_DATE"] = parsed_dates.dt.strftime("%Y-%m-%d")
    flights["MONTH_NAME"] = parsed_dates.dt.strftime("%B")
    flights["IS_CANCELLED"] = flights["CANCELLED"] == 1
    flights["IS_DIVERTED"] = flights["DIVERTED"] == 1
    flights["IS_COMPLETED"] = (~flights["IS_CANCELLED"]) & (~flights["IS_DIVERTED"])

    # IS_ON_TIME: IS_COMPLETED and ARRIVAL_DELAY < ON_TIME_THRESHOLD_MIN, else null
    flights["IS_ON_TIME"] = pd.Series(pd.NA, index=flights.index, dtype="boolean")
    completed_mask = flights["IS_COMPLETED"]
    flights.loc[completed_mask, "IS_ON_TIME"] = (
        flights.loc[completed_mask, "ARRIVAL_DELAY"] < ON_TIME_THRESHOLD_MIN
    )

    # 7. Cancellation reason description
    flights["CANCELLATION_REASON_DESC"] = (
        flights["CANCELLATION_REASON"].map(CANCELLATION_MAP).astype("string")
    )

    # 8. Build timestamps & validate ARRIVAL_DELAY vs ARRIVAL_TIME - SCHEDULED_ARRIVAL
    flights["SCHEDULED_DEPARTURE_TS"] = build_timestamp(
        parsed_dates, flights["SCHEDULED_DEPARTURE"]
    )
    flights["SCHEDULED_ARRIVAL_TS"] = build_timestamp(
        parsed_dates, flights["SCHEDULED_ARRIVAL"]
    )

    # Roll overnight scheduled arrivals to the next day
    overnight_sched = (
        flights["SCHEDULED_ARRIVAL_TS"].notna()
        & flights["SCHEDULED_DEPARTURE_TS"].notna()
        & (flights["SCHEDULED_ARRIVAL_TS"] < flights["SCHEDULED_DEPARTURE_TS"])
    )
    flights.loc[overnight_sched, "SCHEDULED_ARRIVAL_TS"] = (
        flights.loc[overnight_sched, "SCHEDULED_ARRIVAL_TS"] + pd.Timedelta(days=1)
    )

    # Validate ARRIVAL_DELAY on completed flights
    sched_arr_min = hhmm_to_minutes(flights.loc[completed_mask, "SCHEDULED_ARRIVAL"])
    act_arr_min = hhmm_to_minutes(flights.loc[completed_mask, "ARRIVAL_TIME"])
    diff_min = act_arr_min - sched_arr_min
    # Handle midnight wrap (-1440 / +1440)
    diff_min = np.where(diff_min < -720, diff_min + 1440, diff_min)
    diff_min = np.where(diff_min > 720, diff_min - 1440, diff_min)
    given_delay = flights.loc[completed_mask, "ARRIVAL_DELAY"].to_numpy()
    # Allow small tolerance (e.g. > 2 min difference) for timezone/DST or rounding
    mismatch_mask = np.abs(diff_min - given_delay) > 2
    arrival_delay_mismatch_count = int(np.nansum(mismatch_mask))

    # Convert HHMM time columns to HH:MM strings (2400 -> 00:00)
    for col in TIME_COLS:
        flights[col] = hhmm_to_str(flights[col])

    # Format timestamps as ISO strings for clean CSV output
    flights["SCHEDULED_DEPARTURE_TS"] = flights["SCHEDULED_DEPARTURE_TS"].dt.strftime(
        "%Y-%m-%d %H:%M:%S"
    )
    flights["SCHEDULED_ARRIVAL_TS"] = flights["SCHEDULED_ARRIVAL_TS"].dt.strftime(
        "%Y-%m-%d %H:%M:%S"
    )

    # 9. Translate numeric DOT airport IDs to IATA codes before unmapped split
    mapping_path = CLEAN_DIR / "airport_id_to_iata.csv"
    id_map_df = pd.read_csv(mapping_path, dtype="string")
    id_to_iata = dict(zip(id_map_df["AIRPORT_ID"], id_map_df["IATA_CODE"]))

    orig_mapped = flights["ORIGIN_AIRPORT"].map(id_to_iata)
    dest_mapped = flights["DESTINATION_AIRPORT"].map(id_to_iata)
    translated_rows_mask = orig_mapped.notna() | dest_mapped.notna()
    translated_rows_count = int(translated_rows_mask.sum())

    flights["ORIGIN_AIRPORT"] = orig_mapped.fillna(flights["ORIGIN_AIRPORT"])
    flights["DESTINATION_AIRPORT"] = dest_mapped.fillna(flights["DESTINATION_AIRPORT"])
    log_step(
        "airport_id_translation",
        len(flights),
        len(flights),
        f"Translated numeric DOT airport IDs to IATA codes on {translated_rows_count:,} rows",
    )

    # 10. Airport codes check against airports.csv
    valid_airports = set(airports["IATA_CODE"].dropna().unique())
    origin_unmapped = ~flights["ORIGIN_AIRPORT"].isin(valid_airports)
    dest_unmapped = ~flights["DESTINATION_AIRPORT"].isin(valid_airports)
    flights["AIRPORT_UNMAPPED"] = origin_unmapped | dest_unmapped
    flights["ROUTE"] = flights["ORIGIN_AIRPORT"] + "-" + flights["DESTINATION_AIRPORT"]

    unmapped_count = int(flights["AIRPORT_UNMAPPED"].sum())
    unmapped_df = flights.loc[flights["AIRPORT_UNMAPPED"]].copy()
    before = len(flights)
    flights_clean = flights.loc[~flights["AIRPORT_UNMAPPED"]].reset_index(drop=True)
    log_step(
        "05_split_unmapped_airports",
        before,
        len(flights_clean),
        f"Moved {unmapped_count:,} rows with unmapped/numeric airport codes to flights_unmapped_airports.csv",
    )

    # Nulls after cleaning
    nulls_after = flights_clean.isna().sum().to_dict()

    # 10. Save clean datasets
    print("Writing clean CSV outputs...")
    flights_clean.to_csv(CLEAN_DIR / "flights_clean.csv", index=False)
    unmapped_df.to_csv(CLEAN_DIR / "flights_unmapped_airports.csv", index=False)
    airlines.to_csv(CLEAN_DIR / "airlines_clean.csv", index=False)
    airports.to_csv(CLEAN_DIR / "airports_clean.csv", index=False)

    # 11. Save cleaning_log.csv
    log_df = pd.DataFrame(cleaning_log)
    log_df.to_csv(DOCS_DIR / "cleaning_log.csv", index=False)

    # 12. Save airline_kpi_check.csv
    kpi_df = (
        flights_clean.groupby("AIRLINE", as_index=False)
        .agg(
            total_flights=("IS_COMPLETED", "size"),
            completed_flights=("IS_COMPLETED", "sum"),
            cancelled_flights=("IS_CANCELLED", "sum"),
        )
    )
    comp_stats = (
        flights_clean.loc[flights_clean["IS_COMPLETED"]]
        .groupby("AIRLINE", as_index=False)
        .agg(
            avg_dep_delay=("DEPARTURE_DELAY", "mean"),
            avg_arr_delay=("ARRIVAL_DELAY", "mean"),
            on_time_pct=("IS_ON_TIME", lambda s: float(s.mean()) * 100.0),
        )
    )
    kpi_df = kpi_df.merge(comp_stats, on="AIRLINE", how="left")
    kpi_df["cancellation_rate_pct"] = (
        kpi_df["cancelled_flights"] / kpi_df["total_flights"] * 100.0
    )
    kpi_df = kpi_df[
        [
            "AIRLINE",
            "total_flights",
            "completed_flights",
            "cancellation_rate_pct",
            "avg_dep_delay",
            "avg_arr_delay",
            "on_time_pct",
        ]
    ].sort_values("AIRLINE")
    kpi_df.to_csv(DOCS_DIR / "airline_kpi_check.csv", index=False)

    # 13. Route summary for data quality report
    route_counts = flights_clean["ROUTE"].value_counts()
    routes_ge_min = int((route_counts >= MIN_FLIGHTS_PER_ROUTE).sum())

    # 14. Extreme delay stats (kept, not altered)
    dep_min = flights_clean["DEPARTURE_DELAY"].min()
    dep_max = flights_clean["DEPARTURE_DELAY"].max()
    arr_min = flights_clean["ARRIVAL_DELAY"].min()
    arr_max = flights_clean["ARRIVAL_DELAY"].max()

    # 15. Generate docs/data_quality_report.md
    report_lines = [
        "# Data Quality Report — 2015 Flight Delays & Cancellations",
        "",
        "## Configuration",
        f"- `SAMPLE_FRACTION`: `{SAMPLE_FRACTION}` (stratified by `MONTH`, `random_state={RANDOM_STATE}`)",
        f"- `ON_TIME_THRESHOLD_MIN`: `{ON_TIME_THRESHOLD_MIN}` minutes",
        f"- `MIN_FLIGHTS_PER_ROUTE`: `{MIN_FLIGHTS_PER_ROUTE}` (routes meeting threshold in clean sample: `{routes_ge_min:,}`)",
        "",
        "## Cleaning Log",
        "| Step | Rows Before | Rows After | Reason |",
        "|---|---:|---:|---|",
    ]
    for row in cleaning_log:
        report_lines.append(
            f"| {row['step']} | {row['rows_before']:,} | {row['rows_after']:,} | {row['reason']} |"
        )

    report_lines.extend(
        [
            "",
            "## Issues Found & How Each Was Handled",
            f"1. **Unmapped / Numeric Airport Codes**: Translated `{translated_rows_count:,}` rows from numeric DOT IDs to 3-letter IATA codes using `data/clean/airport_id_to_iata.csv`. The remaining `{unmapped_count:,}` rows with unmapped IDs were flagged with `AIRPORT_UNMAPPED=True`, saved to `data/clean/flights_unmapped_airports.csv`, and excluded from `data/clean/flights_clean.csv`.",
            "2. **HHMM Time Formatting & 2400 Midnight Wrap**: Converted `SCHEDULED_DEPARTURE`, `DEPARTURE_TIME`, `WHEELS_OFF`, `WHEELS_ON`, `SCHEDULED_ARRIVAL`, and `ARRIVAL_TIME` to `HH:MM` strings (mapping `2400` to `00:00`). Built `SCHEDULED_DEPARTURE_TS` and `SCHEDULED_ARRIVAL_TS`, rolling `2400` and overnight arrivals (`SCHEDULED_ARRIVAL_TS < SCHEDULED_DEPARTURE_TS`) to the next calendar day.",
            f"3. **Arrival Delay vs Clock Time Check**: On completed flights, `{arrival_delay_mismatch_count:,}` rows had `|ARRIVAL_DELAY - (ARRIVAL_TIME - SCHEDULED_ARRIVAL)| > 2` minutes (after midnight wrap). Original `ARRIVAL_DELAY` values were preserved as given.",
            f"4. **Negative & Extreme Delays**: Early departures/arrivals (negative delays) and extreme values were **preserved without clipping or winsorizing**. Clean sample ranges: `DEPARTURE_DELAY` `[{dep_min}, {dep_max}]`, `ARRIVAL_DELAY` `[{arr_min}, {arr_max}]`.",
            "5. **Cancelled & Diverted Flights**: Retained in `flights_clean.csv`. Delay and time fields for cancelled flights remain null (never converted to 0). `CANCELLATION_REASON` mapped to `CANCELLATION_REASON_DESC`.",
            "6. **Delay Cause Columns**: Left null where null (not filled with 0). Note: US DOT only populates these five columns for significantly delayed flights (typically >= 15 minutes).",
            "",
            "## Null Counts (Before vs After Cleaning)",
            "| Column | Nulls Before (Sampled) | Nulls After (Clean) |",
            "|---|---:|---:|",
        ]
    )
    for col in nulls_before:
        report_lines.append(
            f"| {col} | {nulls_before[col]:,} | {nulls_after.get(col, 0):,} |"
        )

    report_lines.extend(
        [
            "",
            "## Limitations",
            f"- Analysis uses a `{SAMPLE_FRACTION * 100:.0f}%` stratified sample by `MONTH` (`{len(flights_clean):,}` clean rows).",
            "- Rows with numeric/unmapped airport IDs are excluded from `flights_clean.csv` and stored separately in `flights_unmapped_airports.csv`.",
            "- `ARRIVAL_DELAY` is not meaningful for diverted flights (`IS_DIVERTED=True`) and is excluded from `IS_ON_TIME` and completed-flight KPIs.",
        ]
    )

    # 16. Per-month summary for report
    month_summary = (
        flights_clean.groupby("MONTH", as_index=False)
        .agg(
            rows=("IS_CANCELLED", "size"),
            cancelled=("IS_CANCELLED", "sum"),
        )
        .sort_values("MONTH")
    )
    month_summary["cancel_rate_pct"] = (
        month_summary["cancelled"] / month_summary["rows"] * 100.0
    )

    # Unmapped leftovers with names from L_AIRPORT_ID.csv
    l_id_df = pd.read_csv(
        RAW_DIR / "L_AIRPORT_ID.csv",
        dtype={"Code": "string", "Description": "string"},
    )
    id_to_desc = dict(zip(l_id_df["Code"], l_id_df["Description"]))
    unmapped_codes = pd.concat(
        [unmapped_df["ORIGIN_AIRPORT"], unmapped_df["DESTINATION_AIRPORT"]],
        ignore_index=True,
    )
    unmapped_id_counts = unmapped_codes[
        ~unmapped_codes.isin(valid_airports)
    ].value_counts()

    report_lines.extend(
        [
            "",
            "## Per-Month Row Counts & Cancellation Rates (Clean)",
            "| Month | Rows | Share (%) | Cancelled | Cancellation Rate (%) |",
            "|---:|---:|---:|---:|---:|",
        ]
    )
    total_clean = len(flights_clean)
    for _, mrow in month_summary.iterrows():
        share = mrow["rows"] / total_clean * 100.0
        report_lines.append(
            f"| {int(mrow['MONTH'])} | {int(mrow['rows']):,} | {share:.2f}% | {int(mrow['cancelled']):,} | {mrow['cancel_rate_pct']:.2f}% |"
        )

    report_lines.extend(
        [
            "",
            "## Leftover Unmapped Airport IDs",
            "| Airport ID | Appearances | Description (from L_AIRPORT_ID.csv) |",
            "|---|---:|---|",
        ]
    )
    for uid, cnt in unmapped_id_counts.items():
        desc = id_to_desc.get(uid, "<not found>")
        report_lines.append(f"| {uid} | {int(cnt):,} | {desc} |")

    (DOCS_DIR / "data_quality_report.md").write_text("\n".join(report_lines), encoding="utf-8")
    print("Cleaning complete. Outputs written to data/clean/ and docs/.")


if __name__ == "__main__":
    main()
