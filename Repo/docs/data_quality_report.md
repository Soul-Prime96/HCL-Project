# Data Quality Report — 2015 Flight Delays & Cancellations

## Configuration
- `SAMPLE_FRACTION`: `0.15` (stratified by `MONTH`, `random_state=42`)
- `ON_TIME_THRESHOLD_MIN`: `15` minutes
- `MIN_FLIGHTS_PER_ROUTE`: `100` (routes meeting threshold in clean sample: `2,390`)

## Cleaning Log
| Step | Rows Before | Rows After | Reason |
|---|---:|---:|---|
| 01_load_raw | 5,819,079 | 5,819,079 | Loaded raw flights.csv with explicit dtypes |
| 02_stratified_sample | 5,819,079 | 872,863 | Stratified sample by MONTH (frac=0.15, random_state=42) |
| 03_drop_duplicates | 872,863 | 872,863 | No exact duplicate rows found |
| 04_impossible_values | 872,863 | 872,863 | No negative DISTANCE, invalid MONTH, or invalid calendar dates found |
| 05_split_unmapped_airports | 872,863 | 799,938 | Moved 72,925 rows with unmapped/numeric airport codes to flights_unmapped_airports.csv |

## Issues Found & How Each Was Handled
1. **Unmapped / Numeric Airport Codes**: `72,925` rows had `ORIGIN_AIRPORT` or `DESTINATION_AIRPORT` values not present in `airports.csv` (numeric DOT IDs). Flagged with `AIRPORT_UNMAPPED=True`, saved to `data/clean/flights_unmapped_airports.csv`, and excluded from `data/clean/flights_clean.csv`.
2. **HHMM Time Formatting & 2400 Midnight Wrap**: Converted `SCHEDULED_DEPARTURE`, `DEPARTURE_TIME`, `WHEELS_OFF`, `WHEELS_ON`, `SCHEDULED_ARRIVAL`, and `ARRIVAL_TIME` to `HH:MM` strings (mapping `2400` to `00:00`). Built `SCHEDULED_DEPARTURE_TS` and `SCHEDULED_ARRIVAL_TS`, rolling `2400` and overnight arrivals (`SCHEDULED_ARRIVAL_TS < SCHEDULED_DEPARTURE_TS`) to the next calendar day.
3. **Arrival Delay vs Clock Time Check**: On completed flights, `146` rows had `|ARRIVAL_DELAY - (ARRIVAL_TIME - SCHEDULED_ARRIVAL)| > 2` minutes (after midnight wrap). Original `ARRIVAL_DELAY` values were preserved as given.
4. **Negative & Extreme Delays**: Early departures/arrivals (negative delays) and extreme values were **preserved without clipping or winsorizing**. Clean sample ranges: `DEPARTURE_DELAY` `[-82.0, 1649.0]`, `ARRIVAL_DELAY` `[-80.0, 1636.0]`.
5. **Cancelled & Diverted Flights**: Retained in `flights_clean.csv`. Delay and time fields for cancelled flights remain null (never converted to 0). `CANCELLATION_REASON` mapped to `CANCELLATION_REASON_DESC`.
6. **Delay Cause Columns**: Left null where null (not filled with 0). Note: US DOT only populates these five columns for significantly delayed flights (typically >= 15 minutes).

## Null Counts (Before vs After Cleaning)
| Column | Nulls Before (Sampled) | Nulls After (Clean) |
|---|---:|---:|
| YEAR | 0 | 0 |
| MONTH | 0 | 0 |
| DAY | 0 | 0 |
| DAY_OF_WEEK | 0 | 0 |
| AIRLINE | 0 | 0 |
| FLIGHT_NUMBER | 0 | 0 |
| TAIL_NUMBER | 2,299 | 2,237 |
| ORIGIN_AIRPORT | 0 | 0 |
| DESTINATION_AIRPORT | 0 | 0 |
| SCHEDULED_DEPARTURE | 0 | 0 |
| DEPARTURE_TIME | 12,984 | 12,602 |
| DEPARTURE_DELAY | 12,984 | 12,602 |
| TAXI_OUT | 13,421 | 13,024 |
| WHEELS_OFF | 13,421 | 13,024 |
| SCHEDULED_TIME | 0 | 0 |
| ELAPSED_TIME | 15,860 | 15,331 |
| AIR_TIME | 15,860 | 15,331 |
| DISTANCE | 0 | 0 |
| WHEELS_ON | 13,934 | 13,519 |
| TAXI_IN | 13,934 | 13,519 |
| SCHEDULED_ARRIVAL | 0 | 0 |
| ARRIVAL_TIME | 13,934 | 13,519 |
| ARRIVAL_DELAY | 15,860 | 15,331 |
| DIVERTED | 0 | 0 |
| CANCELLED | 0 | 0 |
| CANCELLATION_REASON | 859,310 | 786,783 |
| AIR_SYSTEM_DELAY | 713,328 | 649,391 |
| SECURITY_DELAY | 713,328 | 649,391 |
| AIRLINE_DELAY | 713,328 | 649,391 |
| LATE_AIRCRAFT_DELAY | 713,328 | 649,391 |
| WEATHER_DELAY | 713,328 | 649,391 |

## Limitations
- Analysis uses a `15%` stratified sample by `MONTH` (`799,938` clean rows).
- Rows with numeric/unmapped airport IDs are excluded from `flights_clean.csv` and stored separately in `flights_unmapped_airports.csv`.
- `ARRIVAL_DELAY` is not meaningful for diverted flights (`IS_DIVERTED=True`) and is excluded from `IS_ON_TIME` and completed-flight KPIs.