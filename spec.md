# Airline Delay and Cancellation Analysis

**KPI Definitions and One-Page Project Specification**

Project No. 17, ABES 2nd Year B.Tech Data Analyst Project List  
Prepared by: **Romit Gupta**, **2500321530160**, **AIML-A**  
Date: **14-12-2026**

## Part 1: One-Page Project Specification

**Project title:** Airline Delay and Cancellation Analysis

**Problem statement:** Flight delays and cancellations cost airlines money and cost passengers time, but the raw government data is huge, messy and not directly readable. This project cleans a year of US domestic flight records, stores them in a relational database, and builds KPIs and a dashboard that show which airlines, airports, routes and months perform worst, and why flights are delayed.

**Project objectives:**

- Clean and validate the raw flight data using Python, and document every data quality issue found and how it was handled.
- Design a relational schema (fact and dimension tables) and load the clean data into Oracle.
- Write Oracle SQL queries and views that compute the project KPIs.
- Build a Power BI dashboard with filters and drill-down.
- Verify the KPI values independently and summarize the findings as business insights.

**Scope:**

- In scope: US domestic flights from the 2015 dataset (full year or a documented sample), airline, airport and route level analysis, delay cause analysis, month and day-of-week trends.
- Out of scope: real-time data, delay prediction models, passenger-level or fare data, weather data from external sources.

**Tools and technologies:**

- Python (pandas) for cleaning and validation
- Oracle AI Database 26ai Free and SQL Developer for storage and querying
- Power BI Desktop for the dashboard
- Git and GitHub for version control and submission

**Dataset description:** "2015 Flight Delays and Cancellations" (US Department of Transportation, via Kaggle). It has five files: flights.csv (about 5.8 million flight records), airlines.csv (airline codes and names), airports.csv (airport codes, names, cities, states and coordinates), L_AIRPORT_ID.csv and L_AIRPORT.csv (lookup tables that translate numeric airport IDs into IATA codes). Key flight fields: MONTH, DAY, DAY_OF_WEEK, AIRLINE, ORIGIN_AIRPORT, DESTINATION_AIRPORT, SCHEDULED_DEPARTURE, DEPARTURE_DELAY, SCHEDULED_ARRIVAL, ARRIVAL_DELAY, DISTANCE, DIVERTED, CANCELLED, CANCELLATION_REASON, and the five delay cause columns (AIR_SYSTEM_DELAY, SECURITY_DELAY, AIRLINE_DELAY, LATE_AIRCRAFT_DELAY, WEATHER_DELAY).

**Sample size used:** a 15% stratified random sample (stratified by month, random_state = 42) of the full 5,819,079 records, giving 872,384 rows after cleaning (479 rows with five unmapped airport IDs were excluded)

**Key KPIs:** Total flights, cancellation rate, average departure delay, average arrival delay, on-time performance, delay cause share, and worst-route ranking.

**Expected outcomes:**

- A cleaned dataset and a data quality report.
- Oracle tables, SQL scripts and views.
- A Power BI dashboard (.pbix) showing KPIs by airline, airport, month and route.
- An insights summary with at least five numbers-backed findings.
- A GitHub repository with README, and a demo video.

**Acceptance criteria:**

- Average delay and cancellation rate are correct by airline, airport and month.
- The top 5 worst routes are shown, using a minimum flight count so tiny routes do not dominate.
- Cancelled flights with missing times, negative delays (early flights) and overnight flights are handled correctly and the handling is documented.
- The average delay for 3 airlines is verified manually and matches across Python, Oracle SQL and an Excel check.
- All deliverables are present: problem statement and KPI definitions, ER/star-schema diagram, Python script, Oracle SQL scripts, Power BI file, data quality report, insights summary, README, GitHub repo, demo video.

## Part 2: KPI Definitions

General rules that apply to every KPI below:

- A flight counts as operated if CANCELLED = 0. A flight counts as completed if CANCELLED = 0 and DIVERTED = 0.
- Delays are in minutes. Negative values mean the flight was early and are kept in averages, so the average is not artificially inflated.
- Cancelled flights are kept in the dataset (needed for cancellation rate) but excluded from delay averages.

### KPI 1: Total Flights

- **Purpose and business significance:** Gives the volume behind every other number. A delay average means little without knowing how many flights it comes from.
- **Formula and calculation method:** COUNT of all flight records in the selected filter (airline, airport, month).
- **Required data fields:** Flight record identifier (airline, flight number, date), AIRLINE, ORIGIN_AIRPORT, MONTH.
- **Interpretation of results:** A larger count means the other KPIs for that group are more reliable. Small counts should be treated with caution.

### KPI 2: Cancellation Rate

- **Purpose and business significance:** Measures how often scheduled flights never operate. Cancellations are the most severe service failure for passengers and a direct cost for airlines.
- **Formula and calculation method:** Cancellation Rate (%) = (Number of flights with CANCELLED = 1 / Total scheduled flights) × 100. Total scheduled flights includes cancelled flights.
- **Required data fields:** CANCELLED, and the grouping field (AIRLINE, ORIGIN_AIRPORT or MONTH). CANCELLATION_REASON is used for the breakdown (A = airline, B = weather, C = national air system, D = security).
- **Interpretation of results:** A higher percentage means worse reliability. Spikes in particular months (for example winter) usually point to weather. The reason breakdown shows how much of it the airline could control.

### KPI 3: Average Departure Delay

- **Purpose and business significance:** Shows how late flights leave the gate, which is the starting point of most downstream disruption.
- **Formula and calculation method:** Average Departure Delay = SUM(DEPARTURE_DELAY) / COUNT(operated flights), calculated only over flights where CANCELLED = 0 and DEPARTURE_DELAY is not null.
- **Required data fields:** DEPARTURE_DELAY, CANCELLED, and the grouping field.
- **Interpretation of results:** Higher values mean poorer punctuality at departure. A negative or near-zero value means flights generally leave on or ahead of schedule.

### KPI 4: Average Arrival Delay

- **Purpose and business significance:** Arrival delay is what passengers actually experience (missed connections, late arrivals), and is the standard measure used for airline punctuality.
- **Formula and calculation method:** Average Arrival Delay = SUM(ARRIVAL_DELAY) / COUNT(completed flights), calculated only over flights where CANCELLED = 0, DIVERTED = 0 and ARRIVAL_DELAY is not null.
- **Required data fields:** ARRIVAL_DELAY, CANCELLED, DIVERTED, and the grouping field.
- **Interpretation of results:** Compare with average departure delay. If arrival delay is smaller than departure delay, the airline recovers time in the air. If larger, delays accumulate.

### KPI 5: On-Time Performance (OTP)

- **Purpose and business significance:** A single easy-to-read percentage for punctuality, using the standard US definition that a flight is on time if it arrives less than 15 minutes late.
- **Formula and calculation method:** OTP (%) = (Completed flights with ARRIVAL_DELAY < 15 / Total completed flights) × 100.
- **Required data fields:** ARRIVAL_DELAY, CANCELLED, DIVERTED, and the grouping field.
- **Interpretation of results:** Higher is better. OTP complements the average delay because a few extremely late flights can distort an average while OTP shows how often flights are actually late.

### KPI 6: Delay Cause Share

- **Purpose and business significance:** Explains why flights are late, so airlines and airports know where to act (own operations vs weather vs air traffic control vs late incoming aircraft).
- **Formula and calculation method:** Cause Share (%) = SUM(minutes of one cause) / SUM(minutes of all five causes) × 100, using AIRLINE_DELAY, WEATHER_DELAY, AIR_SYSTEM_DELAY, SECURITY_DELAY and LATE_AIRCRAFT_DELAY.
- **Required data fields:** The five delay cause columns. These are populated only for flights that were significantly delayed, so the share describes delayed flights, not all flights.
- **Interpretation of results:** A large LATE_AIRCRAFT_DELAY share indicates knock-on effects through the day. A large AIRLINE_DELAY share indicates problems the airline controls directly.

### KPI 7: Worst Route Ranking

- **Purpose and business significance:** Identifies specific origin-destination pairs that consistently perform badly, which is actionable for schedule planning.
- **Formula and calculation method:** For each route (ORIGIN_AIRPORT, DESTINATION_AIRPORT), calculate average arrival delay, keep only routes with at least 100 completed flights (for the cancellation-rate ranking, at least 100 scheduled flights), then rank in descending order of average arrival delay and take the top 5.
- **Required data fields:** ORIGIN_AIRPORT, DESTINATION_AIRPORT, ARRIVAL_DELAY, CANCELLED, DIVERTED.
- **Interpretation of results:** Routes at the top of the list are the worst performers. The minimum flight count prevents a route with a handful of flights from ranking first by chance.

## Part 3: Data Handling Rules (Summary)

- Cancelled flights are retained; their missing time and delay values are not treated as zero.
- Negative delays are retained as early arrivals.
- Scheduled and actual times are in HHMM format; the value 2400 and overnight arrivals are converted to proper dates and times.
- Numeric airport identifiers are mapped to IATA airport codes where they appear.
- Every cleaning step is logged with row counts in the data quality report.

