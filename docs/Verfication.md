# Verification: Phase 1b (cleaned flights data)

Checks run on `flights_clean.csv` and on the Oracle `FLIGHTS` table loaded from it.

## 1. Row count per month (CSV = Oracle)

| Month | Rows | Share of total |
|------:|-----:|---------------:|
| 1 | 70,495 | 8.1% |
| 2 | 64,379 | 7.4% |
| 3 | 75,647 | 8.7% |
| 4 | 72,773 | 8.3% |
| 5 | 74,549 | 8.5% |
| 6 | 75,585 | 8.7% |
| 7 | 78,108 | 9.0% |
| 8 | 76,580 | 8.8% |
| 9 | 69,742 | 8.0% |
| 10 | 72,446 | 8.3% |
| 11 | 70,196 | 8.0% |
| 12 | 71,884 | 8.2% |
| **Total** | **872,384** | **100%** |

- All 12 months present; monthly rows sum exactly to the file total.
- October was previously dropped because its airport fields were numeric DOT
  airport IDs instead of IATA codes. Fixed by mapping `L_AIRPORT_ID.csv` to
  `L_AIRPORT.csv` on the description text.
- The same monthly counts were returned by Oracle after the load
  (`SELECT month, COUNT(*) FROM flights GROUP BY month`), and the loader
  rolls back if the Oracle total differs from the CSV total.

## 2. Integrity checks

| Check | Result |
|---|---|
| Fully duplicated rows | 0 |
| Null `ORIGIN_AIRPORT` / `DESTINATION_AIRPORT` | 0 / 0 |
| `ORIGIN_AIRPORT` string length | 3 for all 872,384 rows (IATA format) |
| Rows with `AIRPORT_UNMAPPED = TRUE` | 0 of 872,384 |
| `IS_ON_TIME` vs `ARRIVAL_DELAY < 15` disagreements (completed flights) | 0 |

## 3. Three-tool agreement (AA, DL, WN)

Excel (table on `flights_clean.csv`), Oracle SQL (`FLIGHTS` table) and pandas
were computed independently and agree on every value (6 decimals).

| Measure | AA | DL | WN |
|---|---:|---:|---:|
| Total flights | 109,111 | 131,129 | 189,631 |
| Cancelled | 1,700 | 556 | 2,401 |
| Completed | 107,085 | 130,305 | 186,708 |
| Diverted | 326 | 268 | 522 |
| Cancellation rate % | 1.558046 | 0.424010 | 1.266143 |
| Avg departure delay (non-cancelled) | 9.104077 | 7.439134 | 10.439224 |
| Avg arrival delay (completed) | 3.630378 | 0.284233 | 4.272158 |
| On-time % (completed, arrival delay < 15) | 81.730401 | 86.338207 | 80.949933 |

Definitions: departure delay uses flights with `IS_CANCELLED = 0`; arrival
delay and on-time use `IS_COMPLETED = 1`. Completed + cancelled + diverted =
total for every airline.

## 4. Validator output (Phase 1b)

<!-- Paste the validator's real output here. Not filled in by hand. -->

```
(paste validator output here)
```

## 5. Lookup-table handling

- `L_AIRPORT_ID.csv`: UTF-8, 6,397 rows.
- `L_AIRPORT.csv`: not UTF-8, read with `encoding="latin-1"`, 6,942 rows.
- The ID-to-IATA mapping is deduplicated before the flight-level join, so the
  join does not change the flight row count.

## 6. Open items

- Raw-vs-clean row reconciliation: the raw row count has not been compared to
  872,384, so any rows dropped during cleaning are not yet accounted for.
- Section 4 (validator output) is not filled in.
- Note: all three tools read the cleaned file, so this proves the SQL and
  definitions are consistent, not that the cleaning itself was correct.







  ## Verification of Excel vs Oracle vs Dashboard
  <img src="Excel.png" alt="Verification" width="300"/>
  <img src="Oracle.png" alt="Verification" width="300"/>
  <img src="Dashboard_Page1.png" alt="Verification" width="300"/>
  <img src="Dashboard_Page2.png" alt="Verification" width="300"/>
  <img src="Dashboard_Page3.png" alt="Verification" width="300"/>

  ## Output of validate_flights.py
  <img src="vali_py.png" alt="Output" width="300"/>


  ## Output of verify_load.py
  <img src="ver_load.png" alt="Output" width="300"/>

