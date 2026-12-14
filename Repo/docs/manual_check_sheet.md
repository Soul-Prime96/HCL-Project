# Manual Excel Verification Sheet

Use this sheet to manually verify the Oracle KPI views against `data/clean/flights_clean.csv` in Excel.

**Column letters in `data/clean/flights_clean.csv`**:
- `E`: `AIRLINE`
- `L`: `DEPARTURE_DELAY`
- `W`: `ARRIVAL_DELAY`
- `AH`: `IS_CANCELLED` (`True` / `False`)
- `AJ`: `IS_COMPLETED` (`True` / `False`)
- `AK`: `IS_ON_TIME` (`True` / `False` / blank)

*(Note: Replace `872385` with the last row of your sheet if needed; row 1 is the header.)*

## 1. American Airlines (`AA`)
| Metric | Oracle Result | Excel Formula | Excel Result | Match? |
|---|---:|---|---|---|
| Total Flights | 109,111 | `=COUNTIF(E2:E872385,"AA")` | 109,111 | Yes |
| Completed Flights | 107,085 | `=COUNTIFS(E2:E872385,"AA",AJ2:AJ872385,TRUE)` | 107,085 | Yes |
| Cancelled Flights | 1,700 | `=COUNTIFS(E2:E872385,"AA",AH2:AH872385,TRUE)` | 1,700 | Yes |
| Cancellation Rate % | 1.56% | `=COUNTIFS(E2:E872385,"AA",AH2:AH872385,TRUE)/COUNTIF(E2:E872385,"AA")*100` | 1.558046393 | Yes |
| Avg Departure Delay (min) | 9.10 | `=AVERAGEIFS(L2:L872385,E2:E872385,"AA",AH2:AH872385,FALSE)` | 9.104076864 | Yes |
| Avg Arrival Delay (min) | 3.63 | `=AVERAGEIFS(W2:W872385,E2:E872385,"AA",AJ2:AJ872385,TRUE)` | 3.630377737 | Yes |
| On-Time % | 81.73% | `=COUNTIFS(E2:E872385,"AA",AJ2:AJ872385,TRUE,AK2:AK872385,TRUE)/COUNTIFS(E2:E872385,"AA",AJ2:AJ872385,TRUE)*100` | 81.73040108 | Yes |

## 2. Delta Air Lines (`DL`)
| Metric | Oracle Result | Excel Formula | Excel Result | Match? |
|---|---:|---|---|---|
| Total Flights | 131,129 | `=COUNTIF(E2:E872385,"DL")` | 131,129 | Yes |
| Completed Flights | 130,305 | `=COUNTIFS(E2:E872385,"DL",AJ2:AJ872385,TRUE)` | 130,305 | Yes |
| Cancelled Flights | 556 | `=COUNTIFS(E2:E872385,"DL",AH2:AH872385,TRUE)` | 556 | Yes |
| Cancellation Rate % | 0.42% | `=COUNTIFS(E2:E872385,"DL",AH2:AH872385,TRUE)/COUNTIF(E2:E872385,"DL")*100` | 0.424009944 | Yes |
| Avg Departure Delay (min) | 7.44 | `=AVERAGEIFS(L2:L872385,E2:E872385,"DL",AH2:AH872385,FALSE)` | 7.439133665 | Yes |
| Avg Arrival Delay (min) | 0.28 | `=AVERAGEIFS(W2:W872385,E2:E872385,"DL",AJ2:AJ872385,TRUE)` | 0.284233145 | Yes |
| On-Time % | 86.34% | `=COUNTIFS(E2:E872385,"DL",AJ2:AJ872385,TRUE,AK2:AK872385,TRUE)/COUNTIFS(E2:E872385,"DL",AJ2:AJ872385,TRUE)*100` | 86.33820652 | Yes |

## 3. Southwest Airlines (`WN`)
| Metric | Oracle Result | Excel Formula | Excel Result | Match? |
|---|---:|---|---|---|
| Total Flights | 189,631 | `=COUNTIF(E2:E872385,"WN")` | 189,631 | Yes |
| Completed Flights | 186,708 | `=COUNTIFS(E2:E872385,"WN",AJ2:AJ872385,TRUE)` | 186,708 | Yes |
| Cancelled Flights | 2,401 | `=COUNTIFS(E2:E872385,"WN",AH2:AH872385,TRUE)` | 2,401 | Yes |
| Cancellation Rate % | 1.27% | `=COUNTIFS(E2:E872385,"WN",AH2:AH872385,TRUE)/COUNTIF(E2:E872385,"WN")*100` | 1.266143194 | Yes |
| Avg Departure Delay (min) | 10.44 | `=AVERAGEIFS(L2:L872385,E2:E872385,"WN",AH2:AH872385,FALSE)` | 10.43922448 | Yes |
| Avg Arrival Delay (min) | 4.27 | `=AVERAGEIFS(W2:W872385,E2:E872385,"WN",AJ2:AJ872385,TRUE)` | 4.272157594 | Yes |
| On-Time % | 80.95% | `=COUNTIFS(E2:E872385,"WN",AJ2:AJ872385,TRUE,AK2:AK872385,TRUE)/COUNTIFS(E2:E872385,"WN",AJ2:AJ872385,TRUE)*100` | 80.94993251 | Yes |

## Result

All 21 values match: counts exactly, averages and percentages to at least two decimals. Excel results are taken from the manual check sheet (screenshot in `docs/images/excel_check.png`).