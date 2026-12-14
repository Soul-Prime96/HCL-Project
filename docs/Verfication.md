# Verification
 
Evidence that the cleaned data, the Oracle load, the KPI views and the Power BI dashboard are correct and agree with each other. All figures are from the 15% stratified sample (872,384 flights).
 
## Summary
 
| # | What was checked | How | Result |
|---|---|---|---|
| 1 | Cleaned data is complete and consistent | `python/validate_flights.py`, `docs/data_quality_report.md` | ALL CHECKS PASSED |
| 2 | Oracle star schema matches the cleaned CSV | `python/verify_load.py` | OVERALL VERIFICATION: PASS |
| 3 | KPI views match an independent pandas calculation | `python/verify_kpis.py` | OVERALL KPI VERIFICATION: PASS |
| 4 | Three airlines match across Oracle and Excel | manual Excel check (`docs/manual_check_sheet.md`) | All 21 values match |
| 5 | Dashboard matches Oracle | dashboard screenshots vs Oracle views | All compared values match |
 
## 1. Cleaning validation
 
Raw to clean row reconciliation:
 
| Step | Rows |
|---|---:|
| Raw `flights.csv` | 5,819,079 |
| After 15% stratified sample (by month, `random_state=42`) | 872,863 |
| Clean file (479 rows with five unmappable airport IDs excluded) | 872,384 |
 
October was originally missing: its airport fields held numeric DOT airport IDs instead of IATA codes, and the first cleaning run set those rows aside. The mapping was rebuilt from the two DOT lookup tables (`L_AIRPORT_ID.csv` joined to `L_AIRPORT.csv` on the airport description), and the validator now checks that all 12 months are present. Details are in [`data_quality_report.md`](data_quality_report.md).
 
Output of `python/validate_flights.py` (bottom of the run, with the per-month table):
 
<img src="Images/vali_py.png" alt="validate_flights.py output" width="520"/>
 
Rows and cancellations per month (these match the Oracle counts in section 2):
 
| Month | Rows | Cancelled | Rate |
|---:|---:|---:|---:|
| 1 | 70,495 | 1,737 | 2.46% |
| 2 | 64,379 | 3,044 | 4.73% |
| 3 | 75,647 | 1,735 | 2.29% |
| 4 | 72,773 | 707 | 0.97% |
| 5 | 74,549 | 782 | 1.05% |
| 6 | 75,585 | 1,406 | 1.86% |
| 7 | 78,108 | 743 | 0.95% |
| 8 | 76,580 | 782 | 1.02% |
| 9 | 69,742 | 312 | 0.45% |
| 10 | 72,446 | 397 | 0.55% |
| 11 | 70,196 | 707 | 1.01% |
| 12 | 71,884 | 1,200 | 1.67% |
| **Total** | **872,384** | **13,552** | **1.55%** |
 
**Data quirk found:** 569 cancelled flights carry a `DEPARTURE_DELAY` value in the source data (their `ARRIVAL_DELAY` is empty for all cancelled flights). They are kept as they are, and every departure-delay KPI filters on `IS_CANCELLED = 0`, so they cannot affect an average. This also explains why `DEPARTURE_DELAY` has 859,401 non-null values: 858,832 operated flights plus these 569 rows.
 
## 2. Oracle load verification
 
Output of `python/verify_load.py`:
 
<img src="Images/ver_load.png" alt="verify_load.py output" width="900"/>
 
| Check | Oracle | Cleaned CSV / pandas |
|---|---:|---:|
| `FACT_FLIGHTS` rows | 872,384 | 872,384 |
| `DIM_AIRLINE` / `DIM_AIRPORT` / `DIM_DATE` / `DIM_CANCELLATION_REASON` | 14 / 322 / 365 / 4 | 14 / 322 / 365 / 4 |
| Cancelled / diverted / completed flights | 13,552 / 2,306 / 856,526 | 13,552 / 2,306 / 856,526 |
| Departure delay: sum, non-null count, min, max | 8,068,411, 859,401, -82, 1,649 | same |
| Arrival delay: sum, non-null count, min, max | 3,787,449, 856,526, -81, 1,636 | same |
| Foreign keys | 5 of 5 enabled and validated, 0 orphans | n/a |
 
Negative delays (early flights) and extreme delays over 1,000 minutes survive the load, and cancelled flights keep empty arrival fields (not zeros).
 
Note on check 7 in the screenshot: it compares Oracle with `docs/airline_kpi_check.csv`, which averages **departure delay over completed flights** (AA 9.0561). The KPI views and the dashboard average departure delay over **operated flights**, as defined in [`../spec.md`](../spec.md) (AA 9.1041). Both are internally consistent; they differ only by the 2,306 diverted flights.
 
## 3. KPI views vs independent pandas calculation
 
`python/verify_kpis.py` recomputes every KPI view directly from `data/clean/flights_clean.csv` (not from the Oracle data or any earlier output) and compares it with the views in Oracle. Result: `OVERALL KPI VERIFICATION: PASS`.
 
## 4. Oracle vs Excel (American, Delta, Southwest)
 
The same KPIs were calculated in Excel from `flights_clean.csv` with COUNTIFS and AVERAGEIFS. The formulas and a full cell-by-cell comparison are in [`manual_check_sheet.md`](manual_check_sheet.md).
 
<img src="Images/Oracle.png" alt="Oracle result for AA, DL, WN" width="420"/> <img src="Images/Excel.png" alt="Excel result for AA, DL, WN" width="620"/>
 
| Measure | AA Oracle | AA Excel | DL Oracle | DL Excel | WN Oracle | WN Excel |
|---|---:|---:|---:|---:|---:|---:|
| Total flights | 109,111 | 109,111 | 131,129 | 131,129 | 189,631 | 189,631 |
| Cancelled | 1,700 | 1,700 | 556 | 556 | 2,401 | 2,401 |
| Completed | 107,085 | 107,085 | 130,305 | 130,305 | 186,708 | 186,708 |
| Cancellation rate % | 1.558046 | 1.558046 | 0.424010 | 0.424010 | 1.266143 | 1.266143 |
| Avg departure delay (operated) | 9.104077 | 9.104077 | 7.439134 | 7.439134 | 10.439224 | 10.439224 |
| Avg arrival delay (completed) | 3.630378 | 3.630378 | 0.284233 | 0.284233 | 4.272158 | 4.272158 |
| On-time % | 81.730401 | 81.730401 | 86.338207 | 86.338207 | 80.949933 | 80.949933 |
 
Departure delay uses `IS_CANCELLED = 0`; arrival delay and on-time % use `IS_COMPLETED = 1`. Completed + cancelled + diverted equals total flights for every airline (for AA: 107,085 + 1,700 + 326 = 109,111).
 
## 5. Dashboard vs Oracle
 
**Page 1, filtered to American Airlines:** the cards show 109K flights, cancellation rate 1.56, average departure delay 9.10, average arrival delay 3.63 and on-time 81.73, the same as Oracle.
 
<img src="Images/Dashboard_Page1.png" alt="Dashboard page 1 with AA selected" width="900"/>
 
**Page 2, airline table** (no filter): the dashboard values at two decimals are identical to Oracle's `VW_KPI_BY_AIRLINE`, including the median.
 
| Airline | Flights | Cancelled % | Avg dep | Avg arr | Median arr | On time % |
|---|---:|---:|---:|---:|---:|---:|
| AA (dashboard = Oracle) | 109,111 | 1.56 | 9.10 | 3.63 | -6 | 81.73 |
| DL (dashboard = Oracle) | 131,129 | 0.42 | 7.44 | 0.28 | -8 | 86.34 |
| WN (dashboard = Oracle) | 189,631 | 1.27 | 10.44 | 4.27 | -4 | 80.95 |
| All airlines (dashboard total row) | 872,384 | 1.55 | 9.36 | 4.42 | -5 | 81.38 |
 
<img src="Images/Dashboard_Page2.png" alt="Dashboard page 2" width="900"/>
 
**Page 3, top 5 worst routes and cancellation reasons:**
 
<img src="Images/Dashboard_Page3.png" alt="Dashboard page 3" width="900"/>
 
| Route | Completed flights | Avg arrival delay, dashboard | Avg arrival delay, Oracle `VW_TOP5_WORST_ROUTES` |
|---|---:|---:|---:|
| FAT-DFW | 101 | 35.13 | 35.13 |
| PNS-DFW | 176 | 26.53 | 26.53 |
| DEN-ASE | 154 | 25.95 | 25.95 |
| DCA-JFK | 138 | 25.61 | 25.61 |
| RSW-LGA | 141 | 24.66 | 24.66 |
 
| Cancellation reason | Oracle count | Oracle share | Dashboard donut |
|---|---:|---:|---:|
| Weather | 7,300 | 53.87% | 53.87% |
| Airline/Carrier | 3,844 | 28.36% | 28.36% |
| National Air System | 2,402 | 17.72% | 17.72% |
| Security | 6 | 0.04% | 0.04% |
| **Total** | **13,552** | | |
 
## What this verification does not prove
 
- The Excel, pandas and Oracle checks all read the same cleaned file. They prove the SQL, the DAX and the KPI definitions are consistent with each other, not that the cleaning itself was correct. The cleaning is covered separately by `validate_flights.py` and the data quality report.
- The dashboard comparisons use screenshots of the filtered and unfiltered pages; they are a spot check of the visuals shown, not an exhaustive comparison of every possible slicer combination.
- Route rankings rest on 100 to about 700 flights per route in the sample, so they are indicative rather than definitive.
 