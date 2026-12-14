# Star Schema Design Notes

## Overview
The Oracle AI Database 26ai Free (`FREEPDB1`) schema follows a **star schema** centered on `FACT_FLIGHTS` with four dimension tables:
- `DIM_AIRLINE` (14 rows)
- `DIM_AIRPORT` (322 rows)
- `DIM_DATE` (365 rows covering all 2015 dates in `flights_clean.csv`)
- `DIM_CANCELLATION_REASON` (4 rows: A, B, C, D)

## Design Decisions & Constraints
1. **Oracle Reserved Words**: Column names avoid Oracle reserved words (`DATE`, `YEAR`, `MONTH`, `DAY`, `NUMBER`). Instead, `DIM_DATE` uses `FLIGHT_DATE`, `YEAR_NUM`, `MONTH_NUM`, `DAY_OF_MONTH`, `QUARTER_NUM`.
2. **Surrogate Primary Key**: `FACT_FLIGHTS.FLIGHT_ID` uses `NUMBER GENERATED ALWAYS AS IDENTITY` so each flight row has a unique surrogate key without requiring a separate sequence or natural composite key.
3. **Nullability & Negative Delays**:
   - `DEPARTURE_DELAY`, `ARRIVAL_DELAY`, and all five cause-specific delay columns allow `NULL` (for cancelled/diverted flights) and negative values (for early departures/arrivals). No `>= 0` or `NOT NULL` constraints are placed on them.
   - `TAIL_NUMBER`, `DEPARTURE_TIME`, `WHEELS_OFF`, `WHEELS_ON`, `ARRIVAL_TIME`, `TAXI_OUT`, `TAXI_IN`, `AIR_TIME`, `ELAPSED_TIME`, `CANCELLATION_REASON`, and `IS_ON_TIME` are nullable, matching the validated clean dataset.
   - `IS_CANCELLED`, `IS_DIVERTED`, `IS_COMPLETED`, and `IS_ON_TIME` are stored as `NUMBER(1)` with `CHECK (... IN (0, 1))` constraints.
4. **Post-Load Indexing**: `sql/02_indexes.sql` creates B-tree indexes on all five foreign key columns of `FACT_FLIGHTS` plus a composite index on `(ORIGIN_AIRPORT, DESTINATION_AIRPORT)` for route analysis, applied after bulk loading for faster inserts.
5. **Assumptions**:
   - `AIRPORT_UNMAPPED` and `ROUTE` from `flights_clean.csv` were not stored as separate columns in `FACT_FLIGHTS` because all airports are verified mapped in Step 0B and routes are derived from `(ORIGIN_AIRPORT, DESTINATION_AIRPORT)`.
