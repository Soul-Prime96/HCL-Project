# Data Quality Report — 2015 Flight Delays & Cancellations

## Configuration
- `SAMPLE_FRACTION`: `0.15` (stratified by `MONTH`, `random_state=42`)
- `ON_TIME_THRESHOLD_MIN`: `15` minutes
- `MIN_FLIGHTS_PER_ROUTE`: `100` (routes meeting threshold in clean sample: `2,549`)

## Cleaning Log
| Step | Rows Before | Rows After | Reason |
|---|---:|---:|---|
| 01_load_raw | 5,819,079 | 5,819,079 | Loaded raw flights.csv with explicit dtypes |
| 02_stratified_sample | 5,819,079 | 872,863 | Stratified sample by MONTH (frac=0.15, random_state=42) |
| 03_drop_duplicates | 872,863 | 872,863 | No exact duplicate rows found |
| 04_impossible_values | 872,863 | 872,863 | No negative DISTANCE, invalid MONTH, or invalid calendar dates found |
| airport_id_translation | 872,863 | 872,863 | Translated numeric DOT airport IDs to IATA codes on 72,925 rows |
| 05_split_unmapped_airports | 872,863 | 872,384 | Moved 479 rows with unmapped/numeric airport codes to flights_unmapped_airports.csv |

## Issues Found & How Each Was Handled
1. **Unmapped / Numeric Airport Codes**: Translated `72,925` rows from numeric DOT IDs to 3-letter IATA codes using `data/clean/airport_id_to_iata.csv`. The remaining `479` rows with unmapped IDs were flagged with `AIRPORT_UNMAPPED=True`, saved to `data/clean/flights_unmapped_airports.csv`, and excluded from `data/clean/flights_clean.csv`.
2. **HHMM Time Formatting & 2400 Midnight Wrap**: Converted `SCHEDULED_DEPARTURE`, `DEPARTURE_TIME`, `WHEELS_OFF`, `WHEELS_ON`, `SCHEDULED_ARRIVAL`, and `ARRIVAL_TIME` to `HH:MM` strings (mapping `2400` to `00:00`). Built `SCHEDULED_DEPARTURE_TS` and `SCHEDULED_ARRIVAL_TS`, rolling `2400` and overnight arrivals (`SCHEDULED_ARRIVAL_TS < SCHEDULED_DEPARTURE_TS`) to the next calendar day.
3. **Arrival Delay vs Clock Time Check**: On completed flights, `146` rows had `|ARRIVAL_DELAY - (ARRIVAL_TIME - SCHEDULED_ARRIVAL)| > 2` minutes (after midnight wrap). Original `ARRIVAL_DELAY` values were preserved as given.
4. **Negative & Extreme Delays**: Early departures/arrivals (negative delays) and extreme values were **preserved without clipping or winsorizing**. Clean sample ranges: `DEPARTURE_DELAY` `[-82.0, 1649.0]`, `ARRIVAL_DELAY` `[-81.0, 1636.0]`.
5. **Cancelled & Diverted Flights**: Cancelled and diverted flights are retained. ARRIVAL_DELAY is null for all cancelled flights and no missing values are filled with 0. 569 cancelled flights have a departure delay in the source data; it is kept but excluded from delay averages. remain null (never converted to 0). `CANCELLATION_REASON` mapped to `CANCELLATION_REASON_DESC`.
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
| TAIL_NUMBER | 2,299 | 2,299 |
| ORIGIN_AIRPORT | 0 | 0 |
| DESTINATION_AIRPORT | 0 | 0 |
| SCHEDULED_DEPARTURE | 0 | 0 |
| DEPARTURE_TIME | 12,984 | 12,983 |
| DEPARTURE_DELAY | 12,984 | 12,983 |
| TAXI_OUT | 13,421 | 13,420 |
| WHEELS_OFF | 13,421 | 13,420 |
| SCHEDULED_TIME | 0 | 0 |
| ELAPSED_TIME | 15,860 | 15,858 |
| AIR_TIME | 15,860 | 15,858 |
| DISTANCE | 0 | 0 |
| WHEELS_ON | 13,934 | 13,933 |
| TAXI_IN | 13,934 | 13,933 |
| SCHEDULED_ARRIVAL | 0 | 0 |
| ARRIVAL_TIME | 13,934 | 13,933 |
| ARRIVAL_DELAY | 15,860 | 15,858 |
| DIVERTED | 0 | 0 |
| CANCELLED | 0 | 0 |
| CANCELLATION_REASON | 859,310 | 858,832 |
| AIR_SYSTEM_DELAY | 713,328 | 712,917 |
| SECURITY_DELAY | 713,328 | 712,917 |
| AIRLINE_DELAY | 713,328 | 712,917 |
| LATE_AIRCRAFT_DELAY | 713,328 | 712,917 |
| WEATHER_DELAY | 713,328 | 712,917 |

## Limitations
- Analysis uses a `15%` stratified sample by `MONTH` (`872,384` clean rows).
- Rows with numeric/unmapped airport IDs are excluded from `flights_clean.csv` and stored separately in `flights_unmapped_airports.csv`.
- `ARRIVAL_DELAY` is not meaningful for diverted flights (`IS_DIVERTED=True`) and is excluded from `IS_ON_TIME` and completed-flight KPIs.

## Per-Month Row Counts & Cancellation Rates (Clean)
| Month | Rows | Share (%) | Cancelled | Cancellation Rate (%) |
|---:|---:|---:|---:|---:|
| 1 | 70,495 | 8.08% | 1,737 | 2.46% |
| 2 | 64,379 | 7.38% | 3,044 | 4.73% |
| 3 | 75,647 | 8.67% | 1,735 | 2.29% |
| 4 | 72,773 | 8.34% | 707 | 0.97% |
| 5 | 74,549 | 8.55% | 782 | 1.05% |
| 6 | 75,585 | 8.66% | 1,406 | 1.86% |
| 7 | 78,108 | 8.95% | 743 | 0.95% |
| 8 | 76,580 | 8.78% | 782 | 1.02% |
| 9 | 69,742 | 7.99% | 312 | 0.45% |
| 10 | 72,446 | 8.30% | 397 | 0.55% |
| 11 | 70,196 | 8.05% | 707 | 1.01% |
| 12 | 71,884 | 8.24% | 1,200 | 1.67% |

## Leftover Unmapped Airport IDs
| Airport ID | Appearances | Description (from L_AIRPORT_ID.csv) |
|---|---:|---|
| 11977 | 157 | Green Bay, WI: Green Bay Austin Straubel International |
| 15624 | 113 | Valparaiso, FL: Eglin AFB Destin Fort Walton Beach |
| 10408 | 76 | Appleton, WI: Appleton International |
| 14574 | 68 | Roanoke, VA: Roanoke Blacksburg Regional Woodrum Field |
| 14794 | 65 | St. George, UT: St George Regional |