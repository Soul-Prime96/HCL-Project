# Phase 3 SQL & KPI View Notes

## Views Created (`sql/03_kpi_views.sql`)
1. **`VW_KPI_OVERALL`**: Network-wide totals, cancellation rate %, average departure delay, average arrival delay, and on-time performance % (KPIs 1–5).
2. **`VW_KPI_BY_AIRLINE`**: Airline-level KPIs (1–5) plus `MEDIAN_ARR_DELAY` (`MEDIAN(CASE WHEN IS_COMPLETED = 1 THEN ARRIVAL_DELAY END)`). Median is included because extreme delays (up to ~1,600 minutes) skew the arithmetic mean upward.
3. **`VW_KPI_BY_ORIGIN_AIRPORT`**: Departure-focused KPIs (total departures, cancelled departures, cancellation rate %, average departure delay) with airport metadata (`CITY`, `STATE`, `LATITUDE`, `LONGITUDE`).
4. **`VW_KPI_BY_DEST_AIRPORT`**: Arrival-focused KPIs (total arrivals, completed arrivals, cancelled arrivals, cancellation rate %, average arrival delay, on-time %) with airport metadata.
5. **`VW_KPI_BY_MONTH`**: Monthly KPIs (1–5) across all 12 months of 2015.
6. **`VW_KPI_BY_AIRLINE_MONTH`**: Airline × Month KPIs (1–5), plus `AIRLINE_RANK_IN_MONTH` (`RANK() OVER (PARTITION BY MONTH_NUM ORDER BY AVG_ARR_DELAY ASC)`) and `MOM_ARR_DELAY_CHANGE` (`AVG_ARR_DELAY - LAG(AVG_ARR_DELAY) OVER (PARTITION BY AIRLINE_CODE ORDER BY MONTH_NUM)`).
7. **`VW_KPI_BY_DAY_OF_WEEK`**: KPIs (1–5) grouped by `DAY_OF_WEEK`, `DAY_NAME`, and `IS_WEEKEND`.
8. **`VW_DELAY_CAUSES_OVERALL`**: Total minutes and share % for `AIR_SYSTEM_DELAY`, `SECURITY_DELAY`, `AIRLINE_DELAY`, `LATE_AIRCRAFT_DELAY`, and `WEATHER_DELAY` (KPI 6).
9. **`VW_DELAY_CAUSES_BY_AIRLINE`**: Delay cause minutes and share % by airline (KPI 6).
10. **`VW_CANCELLATION_REASONS`**: Cancelled flight counts, within-airline share %, and overall share % by `DIM_CANCELLATION_REASON` and airline (KPI 2 breakdown).
11. **`VW_ROUTE_KPIS`**: All routes `(ORIGIN_AIRPORT, DESTINATION_AIRPORT)` with at least 100 scheduled flights, showing volume, completed flights, cancellation rate %, average arrival delay, and `WORST_DELAY_RANK`.
12. **`VW_TOP5_WORST_ROUTES`**: Top 5 routes with at least 100 completed flights, ranked descending by `AVG_ARR_DELAY` (KPI 7).
13. **`VW_TOP5_ROUTES_BY_CANCELLATION`**: Top 5 routes with at least 100 scheduled flights, ranked descending by `CANCELLATION_RATE_PCT` (KPI 7).

## Key Assumptions & Edge Cases
- **Operated vs. Completed for Delay Averages**:
  - `AVG_DEP_DELAY` is computed over **operated flights** (`IS_CANCELLED = 0`) with non-null `DEPARTURE_DELAY`, because diverted flights still departed and have valid departure delays.
  - `AVG_ARR_DELAY` is computed over **completed flights** (`IS_COMPLETED = 1`, i.e., neither cancelled nor diverted) with non-null `ARRIVAL_DELAY`, because diverted flights do not have a valid arrival delay at their scheduled destination.
- **Negative Delays**: Early departures and early arrivals (negative delay values) are **kept** in all delay averages and medians.
- **NULL Handling in Delay Causes**: The five delay cause columns are only populated for significantly delayed flights; `NULL` is treated as "not applicable" and never converted to `0`.
- **Divide-by-Zero Protection**: Every division uses `NULLIF(..., 0)` so no view can raise `ORA-01476: divisor is equal to zero`.
- **Precision**: Views retain full floating-point precision for programmatic verification (`python/verify_kpis.py`); presentation rounding (`ROUND(..., 2)`) is applied in `sql/04_kpi_queries.sql` and `docs/kpi_results.md`.
