# Insights Summary: Airline Delay and Cancellation Analysis

Prepared by: [ **Romit Gupta** ], [ **2500321530160** ] | Project 17.

**Data:** a 15% stratified sample (by month) of 2015 US domestic flights: 872,384 scheduled flights, all 12 months. All counts below are sample counts, not real-world totals. Figures come from the Oracle views `VW_KPI_OVERALL`, `VW_KPI_BY_AIRLINE`, `VW_KPI_BY_MONTH`, `VW_DELAY_CAUSES_OVERALL`, `VW_TOP5_WORST_ROUTES`, `VW_TOP5_ROUTES_BY_CANCELLATION` and a cancellation-reason query on `FACT_FLIGHTS`. Definitions are in the KPI specification.

## Findings

### 1. About one completed flight in five lands late
On-time performance (arrival less than 15 minutes late) is **81.4%**, so 18.6% of completed flights arrive 15 minutes or more behind schedule. Cancellations are rarer at **1.55%** (13,552 flights), and 2,306 flights (0.26%) were diverted.

### 2. The typical flight is early; the average is pulled up by a late minority
The overall average arrival delay is 4.4 minutes, but for every one of the 14 airlines the **median** flight lands on time or early (American: average +3.6 minutes, median -6). For all 14 airlines the average is above the median, because a small number of very long delays (the data reaches 1,636 minutes) lifts it. Median and on-time rate describe a typical passenger's experience better than the average does.

### 3. Winter brings cancellations, and most of them are coded as weather
December to March holds 32% of flights but **57% of all cancellations** (7,716 of 13,552). February alone has 4.73% of flights cancelled, the highest of any month, and 2,281 weather-coded cancellations, 31% of the year's weather total. In those four months, **68%** of cancellations (5,248 of 7,716) carry the weather reason, and those four months contain 72% of the year's 7,300 weather-coded cancellations; weather-coded cancellations average about 1,300 a month in winter against about 260 a month in the other eight months. Weather is the largest cancellation reason overall: 53.9% (7,300), ahead of airline/carrier 28.4% (3,844), national air system 17.7% (2,402) and security 0.04% (6).

### 4. Summer brings delays, led by airline-side problems
June is the worst month for delays: average arrival delay **9.7** minutes, average departure delay **14.0** minutes, on-time rate 76.5%, with only 1.86% of flights cancelled. In June the largest cancellation reason is airline/carrier (562 of 1,406, 40%), ahead of weather (489, 35%). The airline/carrier reason is also the largest in April, July, August and September. September and October are the best months: on-time rates of 87.0% and 87.6% and average arrival delays below zero.

### 5. Airlines differ a lot, and size does not guarantee quality
On-time rates range from **69.8% (Spirit)** to **88.9% (Hawaiian)**, a 19-point spread. Among the three largest carriers, Delta is clearly best: 0.42% cancelled, 86.3% on time and an average arrival delay of 0.28 minutes, against 81.7% for American and 80.9% for Southwest. Alaska (87.1%) and Hawaiian also beat Delta on on-time rate. Spirit and Frontier have the highest average arrival delays (14.7 and 12.9 minutes), and Spirit is the only airline whose median flight is not early (0 minutes). For cancellations, American Eagle stands out at **5.13%**, over three times the overall rate, followed by Atlantic Southeast at 2.66%.

### 6. Weather matters far more for cancellations than for delay minutes
Of the 9,410,175 delay minutes with a recorded cause, **late-arriving aircraft** account for 39.9%, airline-controlled problems 32.1%, the national air system 22.8%, weather 5.0% and security 0.1%. Weather is more than half of cancellations (finding 3) but only 5% of delay minutes. A late aircraft is a knock-on effect: one delayed flight delays the next flight flown by the same plane. Caveats: cause data exists only for significantly delayed flights, the shares are minutes (a few very long delays weigh heavily), and in the US data the delay-cause "weather" category covers extreme weather only, so ordinary weather delays appear under the national air system. The 5% should not be read as weather's full effect on delays.

### 7. Route rankings: high averages come from a tail of severe delays
The five routes with the highest average arrival delay (at least 100 completed flights) are FAT-DFW (35.1 minutes), PNS-DFW (26.5), DEN-ASE (25.9), DCA-JFK (25.6) and RSW-LGA (24.7). On all five, the median flight is within about three minutes of schedule (-3, -2.5, 2, 2.5 and 1), so these averages are driven by a minority of severe delays: 10% to 17% of flights on each route ran more than an hour late (FAT-DFW 10 of 101, PNS-DFW 17 of 176, DEN-ASE 25 of 154, DCA-JFK 24 of 138, RSW-LGA 20 of 141). DCA-JFK, DEN-ASE and RSW-LGA show the more persistent pattern.
The highest cancellation rates (at least 100 scheduled flights) are GSO-LGA (13.3%), ASE-LAX (11.4%), MAF-DFW (10.2%), RDU-JFK (9.8%) and DCA-LGA (9.8%). Five of the ten route slots across the two lists involve JFK or LaGuardia, and Aspen appears in both lists. With 100 to about 700 flights per route in the sample, these rankings are indicative, not definitive.

## Cancellations by month and reason (sample counts)

| Month | Weather | Airline/Carrier | National Air System | Security | Total |
|---|---:|---:|---:|---:|---:|
| Jan | 1,006 | 425 | 306 | 0 | 1,737 |
| Feb | 2,281 | 421 | 341 | 1 | 3,044 |
| Mar | 1,119 | 368 | 248 | 0 | 1,735 |
| Apr | 271 | 289 | 147 | 0 | 707 |
| May | 392 | 275 | 115 | 0 | 782 |
| Jun | 489 | 562 | 355 | 0 | 1,406 |
| Jul | 144 | 402 | 197 | 0 | 743 |
| Aug | 190 | 374 | 217 | 1 | 782 |
| Sep | 74 | 166 | 72 | 0 | 312 |
| Oct | 157 | 155 | 85 | 0 | 397 |
| Nov | 335 | 162 | 206 | 4 | 707 |
| Dec | 842 | 245 | 113 | 0 | 1,200 |
| **Year** | **7,300** | **3,844** | **2,402** | **6** | **13,552** |

Each month's total equals the cancelled-flight count in `VW_KPI_BY_MONTH`, and the yearly total equals the 13,552 cancelled flights in `VW_KPI_OVERALL`.

## Limitations
- A 15% sample of a single year: counts are a fraction of real flight numbers and may not represent other years.
- Delay-cause minutes are only recorded for significantly delayed flights.
- Route rankings rest on roughly 100 to 700 sample flights per route, so a few extreme delays can move an average.
- Findings describe patterns in the data. They do not prove why a pattern occurs.
- Airline names are the 2015 operators; some no longer exist under those names.

## How the numbers were checked
Average delay, cancellation rate and on-time percentage for American, Delta and Southwest were calculated three ways (pandas, Oracle SQL and Excel) and agree. The Power BI dashboard cards match the Oracle views for the same filters.