# Airline Delay and Cancellation Analysis

An end-to-end data analytics project on 2015 US domestic flights. **Python** cleans the data, **Oracle SQL** stores it in a star schema and computes the KPIs, and **Power BI** presents them in an interactive three-page dashboard.

Project 17 of the ABES 2nd Year B.Tech Data Analyst Project List.
Author: Romit Gupta | Roll No. 2500321530160 | AIML-A

Demo video: _link to be added_

![Dashboard: overview page](docs/Images/Dashboard_Page1.png)

## What this project answers

- Which airlines, airports, months and routes have the worst delays and cancellation rates?
- How often do flights arrive on time, and what causes delays and cancellations?
- Can every KPI be reproduced independently in pandas, Oracle SQL, Excel and Power BI?

## Headline results

Based on a 15% stratified sample of 2015 flights: 872,384 scheduled flights, all 12 months.

| Metric | Value |
|---|---:|
| Cancellation rate | 1.55% (13,552 flights) |
| Diverted flights | 2,306 |
| Average departure delay (operated flights) | 9.36 min |
| Average arrival delay (completed flights) | 4.42 min |
| On-time performance (arrival under 15 min late) | 81.38% |

| Airline | Flights | Cancelled % | Avg arrival delay | Median arrival delay | On time % |
|---|---:|---:|---:|---:|---:|
| American (AA) | 109,111 | 1.56 | 3.63 | -6 | 81.73 |
| Delta (DL) | 131,129 | 0.42 | 0.28 | -8 | 86.34 |
| Southwest (WN) | 189,631 | 1.27 | 4.27 | -4 | 80.95 |

A few findings (details and caveats in [`docs/insights_summary.md`](docs/insights_summary.md)):

- The typical flight is early: for every airline the median arrival delay is zero or negative, while the average is pulled up by a minority of very late flights.
- December to March holds 32% of flights but 57% of cancellations, and weather is the largest cancellation reason overall (53.9%).
- Late-arriving aircraft account for 39.9% of delay minutes, far more than weather (5.0%, which covers extreme weather only).
- Delta is the most reliable of the three largest carriers; on-time rates across all 14 airlines range from 69.8% (Spirit) to 88.9% (Hawaiian).

## Dashboard

| Overview | Airlines and airports | Routes and causes |
|---|---|---|
| ![Page 1](docs/Images/Dashboard_Page1.png) | ![Page 2](docs/Images/Dashboard_Page2.png) | ![Page 3](docs/Images/Dashboard_Page3.png) |

Open `dashboard.pbix` in Power BI Desktop (Windows). The data is stored inside the file, so no CSV files or database are needed to view it. The "top 5 worst routes" table on page 3 is filtered to the five highest route averages in this sample, among routes with at least 100 completed flights.

## How it works

```mermaid
flowchart LR
    A[Raw CSVs<br/>Kaggle / US DOT] --> B[Python cleaning<br/>pandas]
    B --> C[Clean CSVs]
    C --> D[(Oracle<br/>star schema)]
    D --> E[SQL KPI views]
    E --> F[Power BI dashboard]
    C --> G[Verification<br/>pandas, Excel]
    E --> G
```

1. **Clean (Python).** Cancelled flights are kept (needed for the cancellation rate) but excluded from delay averages. Negative delays (early flights) are kept. Times in HHMM format, `2400` and overnight arrivals are converted to proper timestamps. From October the raw data uses numeric DOT airport IDs instead of IATA codes, so they are translated with the two DOT lookup tables.
2. **Store (Oracle).** A star schema: `FACT_FLIGHTS` plus `DIM_DATE`, `DIM_AIRLINE`, `DIM_AIRPORT` and `DIM_CANCELLATION_REASON`. See [`docs/er_diagram.md`](docs/er_diagram.md) and [`docs/schema_notes.md`](docs/schema_notes.md).
3. **Compute (SQL).** 13 views implement the KPIs (`sql/03_kpi_views.sql`); their results are exported to `outputs/kpi/`.
4. **Present (Power BI).** Slicers for airline, month and airport, with DAX measures that reproduce the same KPI definitions.

## KPI definitions

| KPI | Definition |
|---|---|
| Cancellation rate | cancelled flights / all scheduled flights x 100 |
| Average departure delay | mean departure delay over operated (not cancelled) flights |
| Average arrival delay | mean arrival delay over completed (not cancelled, not diverted) flights |
| On-time % | completed flights with arrival delay under 15 min / completed flights x 100 |
| Delay cause share | minutes for one cause / minutes for all five causes x 100 |
| Worst routes | highest average arrival delay among routes with at least 100 completed flights |

Early flights (negative delays) are kept in averages. Delay-cause columns are only recorded for significantly delayed flights. The full specification is in [`spec.md`](spec.md).

## Repository structure

```
README.md
spec.md                 KPI definitions and one-page project specification
dashboard.pbix          Power BI dashboard (data embedded)
requirements.txt
.env.example            template for Oracle credentials
python/                 cleaning, validation, load, verification and export scripts
sql/                    DDL, indexes, KPI views and example queries
data/clean(zipped).zip          cleaned CSVs (unzip to skip the cleaning steps)
outputs/kpi/            CSV export of every KPI view
docs/                   reports, schema notes, KPI results, insights, VERIFICATION.md
docs/Images/            screenshots used as verification evidence
```

## Data

Source: **2015 Flight Delays and Cancellations** (US Department of Transportation, via Kaggle): `flights.csv` (about 5.8 million rows), `airlines.csv` and `airports.csv`. The two DOT lookup tables `L_AIRPORT_ID.csv` and `L_AIRPORT.csv` translate numeric airport IDs to IATA codes.

The raw files are too large for GitHub and are not committed. To rerun the whole pipeline, download them and place all five files in `data/raw/`. The pipeline uses a 15% stratified sample (by month, `random_state=42`), set by `SAMPLE_FRACTION` in `python/clean_flights.py`.

## How to run

**Prerequisites:** Python 3.10 or newer, Oracle Database Free (or XE), SQL Developer, Power BI Desktop (Windows). All commands run from the repository root.

1. **Install dependencies**
   ```
   pip install -r requirements.txt
   ```
2. **Create the Oracle user.** Connect as `SYSTEM` to the pluggable database (for example `FREEPDB1`) and run:
   ```sql
   CREATE USER flights IDENTIFIED BY "choose_a_password";
   GRANT CREATE SESSION, CREATE TABLE, CREATE VIEW, CREATE SEQUENCE,
         UNLIMITED TABLESPACE TO flights;
   ```
3. **Configure credentials.** Copy `.env.example` to `.env` and fill in `ORA_USER`, `ORA_PASSWORD` and `ORA_DSN` (for example `localhost:1521/FREEPDB1`). `.env` is git-ignored and must never be committed.
4. **Get the cleaned data.** Choose one:
   - **Shortcut (no raw data needed):** unzip `data/clean(zipped).zip` into `data/` so that `data/clean/flights_clean.csv` exists.
   - **Full pipeline (needs the five raw files in `data/raw/`):**
     ```
     python python/00_inspect.py              # schema and sanity check of the raw data
     python python/build_airport_mapping.py   # numeric airport ID -> IATA mapping
     python python/clean_flights.py           # cleaning, writes data/clean/ and docs/ reports
     python python/validate_flights.py        # cleaning validation (all checks should PASS)
     ```
5. **Load into Oracle and verify the load**
   ```
   python python/00_check_oracle.py     # test the Oracle connection
   python python/00b_preload_check.py   # check the clean CSVs before loading
   python python/load_to_oracle.py      # create the star schema and load the data
   python python/verify_load.py         # compare Oracle with the CSVs
   ```
6. **Create the KPI views and verify them**
   ```
   python python/run_kpi_queries.py     # runs sql/03_kpi_views.sql and exports outputs/kpi/*.csv
   python python/verify_kpis.py         # recomputes every KPI in pandas and compares
   ```
7. **Optional: export tables for Power BI** with `python python/export_for_powerbi.py` (writes `outputs/powerbi/`, git-ignored). Not needed to view `dashboard.pbix`.

## Verification

KPIs were checked independently, not only by the code that produced them. Row counts, flag counts, delay sums and monthly counts in Oracle match the cleaned CSV. Every KPI view is recomputed in pandas. Average delay, cancellation rate and on-time % for American, Delta and Southwest were calculated in Excel and match Oracle and the dashboard. Evidence and screenshots are in [`docs/VERIFICATION.md`](docs/VERIFICATION.md); cleaning decisions are in [`docs/data_quality_report.md`](docs/data_quality_report.md).

## Limitations

- A 15% sample of a single year, so counts are a fraction of real flight numbers.
- Delay-cause minutes are only recorded for significantly delayed flights, and the "weather" delay category covers extreme weather only.
- Route rankings rest on roughly 100 to 700 sample flights per route; a few extreme delays can move an average.
- The findings describe patterns in the data. They do not prove why a pattern occurs.
- 479 rows (0.05% of the sample) from five small airports that no lookup table could map were excluded.

## Credits

Data: US Department of Transportation, Bureau of Transportation Statistics, as published on Kaggle ("2015 Flight Delays and Cancellations"). Built as a college project; the dataset belongs to its original publishers.