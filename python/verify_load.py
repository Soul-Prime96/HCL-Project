"""Verify Oracle star schema load against cleaned CSVs and docs/airline_kpi_check.csv."""

import os
import sys
import oracledb
import pandas as pd
from dotenv import load_dotenv


def report(name: str, passed: bool, detail: str = "") -> bool:
    status = "PASS" if passed else "FAIL"
    print(f"[{status}] {name}" + (f" -> {detail}" if detail else ""))
    return passed


def main() -> int:
    load_dotenv()
    user = os.getenv("ORA_USER")
    password = os.getenv("ORA_PASSWORD")
    dsn = os.getenv("ORA_DSN")

    if not user or not password or not dsn:
        print("ERROR: Missing ORA_USER, ORA_PASSWORD, or ORA_DSN in .env")
        return 1

    flights_df = pd.read_csv("data/clean/flights_clean.csv", low_memory=False)
    airlines_df = pd.read_csv("data/clean/airlines_clean.csv")
    airports_df = pd.read_csv("data/clean/airports_clean.csv")
    kpi_df = pd.read_csv("docs/airline_kpi_check.csv")

    all_passed = True

    with oracledb.connect(user=user, password=password, dsn=dsn) as conn:
        with conn.cursor() as cur:
            # 1. Row counts
            cur.execute("SELECT COUNT(*) FROM FACT_FLIGHTS")
            ora_fact_cnt = cur.fetchone()[0]
            all_passed &= report(
                "1a. FACT_FLIGHTS row count",
                ora_fact_cnt == len(flights_df),
                f"Oracle={ora_fact_cnt:,}, CSV={len(flights_df):,}",
            )

            cur.execute("SELECT COUNT(*) FROM DIM_AIRLINE")
            ora_air_cnt = cur.fetchone()[0]
            all_passed &= report(
                "1b. DIM_AIRLINE row count",
                ora_air_cnt == len(airlines_df),
                f"Oracle={ora_air_cnt}, CSV={len(airlines_df)}",
            )

            cur.execute("SELECT COUNT(*) FROM DIM_AIRPORT")
            ora_apt_cnt = cur.fetchone()[0]
            all_passed &= report(
                "1c. DIM_AIRPORT row count",
                ora_apt_cnt == len(airports_df),
                f"Oracle={ora_apt_cnt}, CSV={len(airports_df)}",
            )

            cur.execute("SELECT COUNT(*) FROM DIM_DATE")
            ora_date_cnt = cur.fetchone()[0]
            csv_date_cnt = flights_df["FLIGHT_DATE"].nunique()
            all_passed &= report(
                "1d. DIM_DATE row count",
                ora_date_cnt == csv_date_cnt,
                f"Oracle={ora_date_cnt}, CSV unique dates={csv_date_cnt}",
            )

            cur.execute("SELECT COUNT(*) FROM DIM_CANCELLATION_REASON")
            ora_cr_cnt = cur.fetchone()[0]
            all_passed &= report(
                "1e. DIM_CANCELLATION_REASON row count",
                ora_cr_cnt == 4,
                f"Oracle={ora_cr_cnt}, Expected=4",
            )

            # 2. Flag counts
            cur.execute(
                """SELECT SUM(IS_CANCELLED), SUM(IS_DIVERTED), SUM(IS_COMPLETED)
                   FROM FACT_FLIGHTS"""
            )
            ora_canc, ora_div, ora_comp = cur.fetchone()
            pd_canc = int(flights_df["IS_CANCELLED"].sum())
            pd_div = int(flights_df["IS_DIVERTED"].sum())
            pd_comp = int(flights_df["IS_COMPLETED"].sum())
            all_passed &= report(
                "2. Flag counts (IS_CANCELLED, IS_DIVERTED, IS_COMPLETED)",
                (ora_canc, ora_div, ora_comp) == (pd_canc, pd_div, pd_comp),
                f"Oracle=({ora_canc:,}, {ora_div:,}, {ora_comp:,}), Pandas=({pd_canc:,}, {pd_div:,}, {pd_comp:,})",
            )

            # 3. Delay SUM, COUNT, MIN, MAX + negative & extreme (>1000) check
            cur.execute(
                """SELECT SUM(DEPARTURE_DELAY), COUNT(DEPARTURE_DELAY), MIN(DEPARTURE_DELAY), MAX(DEPARTURE_DELAY),
                          SUM(ARRIVAL_DELAY), COUNT(ARRIVAL_DELAY), MIN(ARRIVAL_DELAY), MAX(ARRIVAL_DELAY)
                   FROM FACT_FLIGHTS"""
            )
            (
                o_dep_sum, o_dep_cnt, o_dep_min, o_dep_max,
                o_arr_sum, o_arr_cnt, o_arr_min, o_arr_max,
            ) = cur.fetchone()
            p_dep_sum = int(flights_df["DEPARTURE_DELAY"].sum())
            p_dep_cnt = int(flights_df["DEPARTURE_DELAY"].count())
            p_dep_min = int(flights_df["DEPARTURE_DELAY"].min())
            p_dep_max = int(flights_df["DEPARTURE_DELAY"].max())
            p_arr_sum = int(flights_df["ARRIVAL_DELAY"].sum())
            p_arr_cnt = int(flights_df["ARRIVAL_DELAY"].count())
            p_arr_min = int(flights_df["ARRIVAL_DELAY"].min())
            p_arr_max = int(flights_df["ARRIVAL_DELAY"].max())

            dep_ok = (o_dep_sum, o_dep_cnt, o_dep_min, o_dep_max) == (p_dep_sum, p_dep_cnt, p_dep_min, p_dep_max)
            arr_ok = (o_arr_sum, o_arr_cnt, o_arr_min, o_arr_max) == (p_arr_sum, p_arr_cnt, p_arr_min, p_arr_max)
            neg_ext_ok = (o_dep_min < 0 and o_arr_min < 0 and o_dep_max > 1000 and o_arr_max > 1000)
            all_passed &= report(
                "3. Delay SUM/COUNT/MIN/MAX & negative/extreme (>1000) preservation",
                dep_ok and arr_ok and neg_ext_ok,
                f"DEP(sum={o_dep_sum:,}, cnt={o_dep_cnt:,}, min={o_dep_min}, max={o_dep_max}) "
                f"ARR(sum={o_arr_sum:,}, cnt={o_arr_cnt:,}, min={o_arr_min}, max={o_arr_max})",
            )

            # 4. Cancelled flights & NULL preservation
            cur.execute(
                """SELECT COUNT(*), COUNT(DEPARTURE_DELAY), COUNT(ARRIVAL_DELAY),
                          COUNT(DEPARTURE_TIME), COUNT(ARRIVAL_TIME)
                   FROM FACT_FLIGHTS WHERE IS_CANCELLED = 1"""
            )
            c_tot, c_dep_d, c_arr_d, c_dep_t, c_arr_t = cur.fetchone()
            pd_c_df = flights_df[flights_df["IS_CANCELLED"] == True]
            pd_null_ok = (
                c_tot == len(pd_c_df)
                and c_dep_d == int(pd_c_df["DEPARTURE_DELAY"].count())
                and c_arr_d == int(pd_c_df["ARRIVAL_DELAY"].count())
                and c_dep_t == int(pd_c_df["DEPARTURE_TIME"].count())
                and c_arr_t == int(pd_c_df["ARRIVAL_TIME"].count())
            )
            all_passed &= report(
                "4. Cancelled flights & NULL preservation",
                pd_null_ok and c_tot > 0,
                f"Cancelled={c_tot:,}, non-null ARRIVAL_DELAY={c_arr_d}, ARRIVAL_TIME={c_arr_t}",
            )

            # 5. No orphan FKs & all FK constraints enabled and validated
            cur.execute(
                """SELECT CONSTRAINT_NAME, STATUS, VALIDATED
                   FROM USER_CONSTRAINTS
                   WHERE TABLE_NAME = 'FACT_FLIGHTS' AND CONSTRAINT_TYPE = 'R'"""
            )
            fks = cur.fetchall()
            fk_ok = len(fks) == 5 and all(s == "ENABLED" and v == "VALIDATED" for _, s, v in fks)
            all_passed &= report(
                "5. All 5 FK constraints enabled and validated (no orphans)",
                fk_ok,
                f"FKs={[(n, s, v) for n, s, v in fks]}",
            )

            # 6. Monthly row counts and cancellation rates
            cur.execute(
                """SELECT d.MONTH_NUM, COUNT(*), ROUND(AVG(f.IS_CANCELLED) * 100, 6)
                   FROM FACT_FLIGHTS f
                   JOIN DIM_DATE d ON f.DATE_KEY = d.DATE_KEY
                   GROUP BY d.MONTH_NUM
                   ORDER BY d.MONTH_NUM"""
            )
            ora_months = cur.fetchall()
            pd_months = (
                flights_df.groupby("MONTH")
                .agg(cnt=("IS_CANCELLED", "size"), rate=("IS_CANCELLED", lambda s: round(s.mean() * 100, 6)))
                .reset_index()
            )
            month_match = len(ora_months) == 12
            for (om, ocnt, orate), (_, prow) in zip(ora_months, pd_months.iterrows()):
                if om != int(prow["MONTH"]) or ocnt != int(prow["cnt"]) or abs(float(orate) - float(prow["rate"])) > 1e-4:
                    month_match = False
                    break
            all_passed &= report("6. Monthly row counts & cancellation rates (all 12 months)", month_match)

            # 7. Three airlines comparison (AA, DL, WN) against pandas and docs/airline_kpi_check.csv
            print("\n7. Airline KPI comparison (Oracle vs Pandas vs docs/airline_kpi_check.csv):")
            sample_airlines = ["AA", "DL", "WN"]
            kpi_match = True
            for code in sample_airlines:
                cur.execute(
                    """SELECT COUNT(*),
                              AVG(IS_CANCELLED) * 100,
                              AVG(CASE WHEN IS_COMPLETED = 1 THEN ARRIVAL_DELAY END),
                              AVG(CASE WHEN IS_COMPLETED = 1 THEN DEPARTURE_DELAY END)
                       FROM FACT_FLIGHTS
                       WHERE AIRLINE_CODE = :1""",
                    [code],
                )
                o_tot, o_cr, o_arr, o_dep = cur.fetchone()

                sub = flights_df[flights_df["AIRLINE"] == code]
                sub_comp = sub[sub["IS_COMPLETED"] == True]
                p_tot = len(sub)
                p_cr = sub["IS_CANCELLED"].mean() * 100
                p_arr = sub_comp["ARRIVAL_DELAY"].mean()
                p_dep = sub_comp["DEPARTURE_DELAY"].mean()

                k_row = kpi_df[kpi_df["AIRLINE"] == code].iloc[0]
                k_tot = int(k_row["total_flights"])
                k_cr = float(k_row["cancellation_rate_pct"])
                k_arr = float(k_row["avg_arr_delay"])
                k_dep = float(k_row["avg_dep_delay"])

                diff_ok = (
                    o_tot == p_tot == k_tot
                    and abs(o_cr - p_cr) < 1e-6
                    and abs(o_cr - k_cr) < 1e-6
                    and abs(o_arr - p_arr) < 1e-6
                    and abs(o_arr - k_arr) < 1e-6
                    and abs(o_dep - p_dep) < 1e-6
                    and abs(o_dep - k_dep) < 1e-6
                )
                kpi_match &= diff_ok
                print(
                    f"  {code}: Oracle(tot={o_tot:,}, canc={o_cr:.4f}%, arr={o_arr:.4f}, dep={o_dep:.4f}) | "
                    f"Pandas(tot={p_tot:,}, canc={p_cr:.4f}%, arr={p_arr:.4f}, dep={p_dep:.4f}) | "
                    f"KPI_CSV(tot={k_tot:,}, canc={k_cr:.4f}%, arr={k_arr:.4f}, dep={k_dep:.4f})"
                )
            all_passed &= report("7. Airline KPIs match Pandas and airline_kpi_check.csv", kpi_match)

    print("\nOVERALL VERIFICATION:", "PASS" if all_passed else "FAIL")
    return 0 if all_passed else 1


if __name__ == "__main__":
    sys.exit(main())
