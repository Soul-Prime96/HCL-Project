# Phase 2 Load Report

## Summary
- **Database**: Oracle AI Database 26ai Free (`23.26.4.0.0`, PDB `FREEPDB1`, user `FLIGHTS`)
- **Total Load Time**: 80.3 seconds (`python/load_to_oracle.py`, batch size 10,000)

## Rows Loaded per Table
| Table | Rows Loaded | Source |
|---|---:|---|
| `DIM_AIRLINE` | 14 | `data/clean/airlines_clean.csv` |
| `DIM_AIRPORT` | 322 | `data/clean/airports_clean.csv` |
| `DIM_CANCELLATION_REASON` | 4 | Static lookup (A, B, C, D) |
| `DIM_DATE` | 365 | Unique `FLIGHT_DATE` values in `flights_clean.csv` |
| `FACT_FLIGHTS` | 872,384 | `data/clean/flights_clean.csv` |

## Verification Results (`python/verify_load.py`)
All 7 verification checks **PASSED**:
1. **Row counts**: `FACT_FLIGHTS` (872,384), `DIM_AIRLINE` (14), `DIM_AIRPORT` (322), `DIM_DATE` (365), `DIM_CANCELLATION_REASON` (4) all match CSVs.
2. **Flag counts**: `IS_CANCELLED` (13,552), `IS_DIVERTED` (2,306), `IS_COMPLETED` (856,526) match pandas exactly.
3. **Delay statistics**: `DEPARTURE_DELAY` (sum=8,068,411, count=859,401, min=-82, max=1,649) and `ARRIVAL_DELAY` (sum=3,787,449, count=856,526, min=-81, max=1,636) match pandas; negative and extreme (>1,000) values preserved.
4. **Cancelled flights & NULL preservation**: 13,552 cancelled flights loaded with `ARRIVAL_DELAY` and `ARRIVAL_TIME` remaining NULL.
5. **Foreign key integrity**: All 5 FK constraints (`FK_FLIGHTS_DATE`, `FK_FLIGHTS_AIRLINE`, `FK_FLIGHTS_ORIGIN`, `FK_FLIGHTS_DEST`, `FK_FLIGHTS_CANCEL_REASON`) are `ENABLED` and `VALIDATED` with 0 orphan keys.
6. **Monthly distribution**: Row counts and cancellation rates match pandas across all 12 months.
7. **Airline KPI spot-check (`AA`, `DL`, `WN`)**: Total flights, cancellation rate, average arrival delay, and average departure delay over completed flights match both pandas and `docs/airline_kpi_check.csv`. **Note:** departure delay in this check is averaged over completed flights (a Phase 1 convention), so it differs slightly from the KPI definition in docs/sql_notes.md and the dashboard, which averages over operated flights (for example AA 9.056 here vs 9.104 in VW_KPI_BY_AIRLINE).
