"""Independently recompute all Phase 3 KPIs in pandas and compare against Oracle views."""

import os
import sys
import numpy as np
import oracledb
import pandas as pd
from dotenv import load_dotenv

TOL = 1e-6


def check_view(name: str, ora_df: pd.DataFrame, pd_df: pd.DataFrame, key_cols: list[str], num_cols: list[str]) -> bool:
    if len(ora_df) != len(pd_df):
        print(f"[FAIL] {name}: row count mismatch Oracle={len(ora_df)} vs Pandas={len(pd_df)}")
        return False

    if key_cols:
        merged = pd.merge(ora_df, pd_df, on=key_cols, suffixes=("_ora", "_pd"), how="inner")
        if len(merged) != len(ora_df):
            print(f"[FAIL] {name}: key join mismatch ({len(merged)} vs {len(ora_df)})")
            return False
    else:
        merged = pd.concat(
            [ora_df.add_suffix("_ora").reset_index(drop=True), pd_df.add_suffix("_pd").reset_index(drop=True)],
            axis=1,
        )

    max_diff = 0.0
    for col in num_cols:
        s_ora = pd.to_numeric(merged[f"{col}_ora"], errors="coerce")
        s_pd = pd.to_numeric(merged[f"{col}_pd"], errors="coerce")
        # Both NaN is fine; mismatch in NaN is not
        nan_mismatch = (s_ora.isna() != s_pd.isna()).any()
        if nan_mismatch:
            print(f"[FAIL] {name}: NaN mismatch in column {col}")
            return False
        diff = (s_ora - s_pd).abs().max()
        if pd.notna(diff) and diff > max_diff:
            max_diff = float(diff)

    passed = max_diff <= TOL
    status = "PASS" if passed else "FAIL"
    print(f"[{status}] {name} (rows={len(ora_df):,}, max_abs_diff={max_diff:.3e})")
    return passed


def compute_kpis(df: pd.DataFrame) -> dict:
    tot = len(df)
    canc = int(df["IS_CANCELLED"].sum())
    comp = int(df["IS_COMPLETED"].sum())
    op = int((~df["IS_CANCELLED"].astype(bool)).sum())
    canc_rate = canc * 100.0 / tot if tot else np.nan
    avg_dep = df.loc[~df["IS_CANCELLED"].astype(bool), "DEPARTURE_DELAY"].mean()
    avg_arr = df.loc[df["IS_COMPLETED"].astype(bool), "ARRIVAL_DELAY"].mean()
    on_time = (
        df.loc[df["IS_COMPLETED"].astype(bool) & (df["IS_ON_TIME"] == True)].shape[0] * 100.0 / comp
        if comp
        else np.nan
    )
    return {
        "TOTAL_FLIGHTS": tot,
        "CANCELLED_FLIGHTS": canc,
        "COMPLETED_FLIGHTS": comp,
        "OPERATED_FLIGHTS": op,
        "CANCELLATION_RATE_PCT": canc_rate,
        "AVG_DEP_DELAY": avg_dep,
        "AVG_ARR_DELAY": avg_arr,
        "ON_TIME_PCT": on_time,
    }


def main() -> int:
    load_dotenv()
    user = os.getenv("ORA_USER")
    password = os.getenv("ORA_PASSWORD")
    dsn = os.getenv("ORA_DSN")

    if not user or not password or not dsn:
        print("ERROR: Missing ORA_USER, ORA_PASSWORD, or ORA_DSN in .env")
        return 1

    print("Loading data/clean/flights_clean.csv...")
    f = pd.read_csv("data/clean/flights_clean.csv", low_memory=False)

    # Verify IS_ON_TIME consistency: completed & ARRIVAL_DELAY < 15
    comp_mask = f["IS_COMPLETED"].astype(bool)
    expected_on_time = f.loc[comp_mask, "ARRIVAL_DELAY"] < 15
    actual_on_time = f.loc[comp_mask, "IS_ON_TIME"].astype(bool)
    assert (expected_on_time == actual_on_time).all(), "IS_ON_TIME inconsistent with ARRIVAL_DELAY < 15!"
    print("[PASS] IS_ON_TIME is 100% consistent with ARRIVAL_DELAY < 15 on completed flights")

    all_passed = True

    with oracledb.connect(user=user, password=password, dsn=dsn) as conn:
        def read_view(vname: str) -> pd.DataFrame:
            return pd.read_sql(f"SELECT * FROM {vname}", conn)

        # 1. VW_KPI_OVERALL
        ora_ov = read_view("VW_KPI_OVERALL")
        pd_ov = pd.DataFrame([compute_kpis(f)])
        all_passed &= check_view(
            "VW_KPI_OVERALL",
            ora_ov,
            pd_ov,
            [],
            ["TOTAL_FLIGHTS", "CANCELLED_FLIGHTS", "COMPLETED_FLIGHTS", "CANCELLATION_RATE_PCT", "AVG_DEP_DELAY", "AVG_ARR_DELAY", "ON_TIME_PCT"],
        )

        # 2. VW_KPI_BY_AIRLINE
        ora_al = read_view("VW_KPI_BY_AIRLINE")
        rows = []
        for code, grp in f.groupby("AIRLINE"):
            d = compute_kpis(grp)
            d["AIRLINE_CODE"] = code
            d["MEDIAN_ARR_DELAY"] = grp.loc[grp["IS_COMPLETED"].astype(bool), "ARRIVAL_DELAY"].median()
            rows.append(d)
        pd_al = pd.DataFrame(rows)
        all_passed &= check_view(
            "VW_KPI_BY_AIRLINE",
            ora_al,
            pd_al,
            ["AIRLINE_CODE"],
            ["TOTAL_FLIGHTS", "CANCELLED_FLIGHTS", "COMPLETED_FLIGHTS", "CANCELLATION_RATE_PCT", "AVG_DEP_DELAY", "AVG_ARR_DELAY", "MEDIAN_ARR_DELAY", "ON_TIME_PCT"],
        )

        # 3. VW_KPI_BY_ORIGIN_AIRPORT
        ora_org = read_view("VW_KPI_BY_ORIGIN_AIRPORT")
        rows = []
        for code, grp in f.groupby("ORIGIN_AIRPORT"):
            d = compute_kpis(grp)
            rows.append({
                "AIRPORT_CODE": code,
                "TOTAL_DEPARTURES": d["TOTAL_FLIGHTS"],
                "CANCELLED_DEPARTURES": d["CANCELLED_FLIGHTS"],
                "CANCELLATION_RATE_PCT": d["CANCELLATION_RATE_PCT"],
                "AVG_DEP_DELAY": d["AVG_DEP_DELAY"],
            })
        pd_org = pd.DataFrame(rows)
        all_passed &= check_view(
            "VW_KPI_BY_ORIGIN_AIRPORT",
            ora_org,
            pd_org,
            ["AIRPORT_CODE"],
            ["TOTAL_DEPARTURES", "CANCELLED_DEPARTURES", "CANCELLATION_RATE_PCT", "AVG_DEP_DELAY"],
        )

        # 4. VW_KPI_BY_DEST_AIRPORT
        ora_dst = read_view("VW_KPI_BY_DEST_AIRPORT")
        rows = []
        for code, grp in f.groupby("DESTINATION_AIRPORT"):
            d = compute_kpis(grp)
            rows.append({
                "AIRPORT_CODE": code,
                "TOTAL_ARRIVALS": d["TOTAL_FLIGHTS"],
                "COMPLETED_ARRIVALS": d["COMPLETED_FLIGHTS"],
                "CANCELLED_ARRIVALS": d["CANCELLED_FLIGHTS"],
                "CANCELLATION_RATE_PCT": d["CANCELLATION_RATE_PCT"],
                "AVG_ARR_DELAY": d["AVG_ARR_DELAY"],
                "ON_TIME_PCT": d["ON_TIME_PCT"],
            })
        pd_dst = pd.DataFrame(rows)
        all_passed &= check_view(
            "VW_KPI_BY_DEST_AIRPORT",
            ora_dst,
            pd_dst,
            ["AIRPORT_CODE"],
            ["TOTAL_ARRIVALS", "COMPLETED_ARRIVALS", "CANCELLED_ARRIVALS", "CANCELLATION_RATE_PCT", "AVG_ARR_DELAY", "ON_TIME_PCT"],
        )

        # 5. VW_KPI_BY_MONTH
        ora_mo = read_view("VW_KPI_BY_MONTH")
        rows = []
        for m, grp in f.groupby("MONTH"):
            d = compute_kpis(grp)
            d["MONTH_NUM"] = int(m)
            rows.append(d)
        pd_mo = pd.DataFrame(rows)
        all_passed &= check_view(
            "VW_KPI_BY_MONTH",
            ora_mo,
            pd_mo,
            ["MONTH_NUM"],
            ["TOTAL_FLIGHTS", "CANCELLED_FLIGHTS", "COMPLETED_FLIGHTS", "CANCELLATION_RATE_PCT", "AVG_DEP_DELAY", "AVG_ARR_DELAY", "ON_TIME_PCT"],
        )

        # 6. VW_KPI_BY_AIRLINE_MONTH
        ora_am = read_view("VW_KPI_BY_AIRLINE_MONTH")
        rows = []
        for (code, m), grp in f.groupby(["AIRLINE", "MONTH"]):
            d = compute_kpis(grp)
            d["AIRLINE_CODE"] = code
            d["MONTH_NUM"] = int(m)
            rows.append(d)
        pd_am = pd.DataFrame(rows).sort_values(["AIRLINE_CODE", "MONTH_NUM"])
        pd_am["AIRLINE_RANK_IN_MONTH"] = pd_am.groupby("MONTH_NUM")["AVG_ARR_DELAY"].rank(method="min", ascending=True)
        pd_am["MOM_ARR_DELAY_CHANGE"] = pd_am.groupby("AIRLINE_CODE")["AVG_ARR_DELAY"].diff()
        all_passed &= check_view(
            "VW_KPI_BY_AIRLINE_MONTH",
            ora_am,
            pd_am,
            ["AIRLINE_CODE", "MONTH_NUM"],
            ["TOTAL_FLIGHTS", "CANCELLATION_RATE_PCT", "AVG_ARR_DELAY", "AIRLINE_RANK_IN_MONTH", "MOM_ARR_DELAY_CHANGE"],
        )

        # 7. VW_KPI_BY_DAY_OF_WEEK
        ora_dow = read_view("VW_KPI_BY_DAY_OF_WEEK")
        rows = []
        for dow, grp in f.groupby("DAY_OF_WEEK"):
            d = compute_kpis(grp)
            d["DAY_OF_WEEK"] = int(dow)
            rows.append(d)
        pd_dow = pd.DataFrame(rows)
        all_passed &= check_view(
            "VW_KPI_BY_DAY_OF_WEEK",
            ora_dow,
            pd_dow,
            ["DAY_OF_WEEK"],
            ["TOTAL_FLIGHTS", "CANCELLED_FLIGHTS", "COMPLETED_FLIGHTS", "CANCELLATION_RATE_PCT", "AVG_DEP_DELAY", "AVG_ARR_DELAY", "ON_TIME_PCT"],
        )

        # 8. VW_DELAY_CAUSES_OVERALL
        ora_dco = read_view("VW_DELAY_CAUSES_OVERALL")
        cause_cols = ["AIR_SYSTEM_DELAY", "SECURITY_DELAY", "AIRLINE_DELAY", "LATE_AIRCRAFT_DELAY", "WEATHER_DELAY"]
        sums = {c: f[c].sum() for c in cause_cols}
        tot_c = sum(sums.values())
        pd_dco = pd.DataFrame([{
            "AIR_SYSTEM_MIN": sums["AIR_SYSTEM_DELAY"],
            "SECURITY_MIN": sums["SECURITY_DELAY"],
            "AIRLINE_MIN": sums["AIRLINE_DELAY"],
            "LATE_AIRCRAFT_MIN": sums["LATE_AIRCRAFT_DELAY"],
            "WEATHER_MIN": sums["WEATHER_DELAY"],
            "TOTAL_CAUSE_MIN": tot_c,
            "AIR_SYSTEM_PCT": sums["AIR_SYSTEM_DELAY"] * 100.0 / tot_c,
            "SECURITY_PCT": sums["SECURITY_DELAY"] * 100.0 / tot_c,
            "AIRLINE_PCT": sums["AIRLINE_DELAY"] * 100.0 / tot_c,
            "LATE_AIRCRAFT_PCT": sums["LATE_AIRCRAFT_DELAY"] * 100.0 / tot_c,
            "WEATHER_PCT": sums["WEATHER_DELAY"] * 100.0 / tot_c,
        }])
        all_passed &= check_view(
            "VW_DELAY_CAUSES_OVERALL",
            ora_dco,
            pd_dco,
            [],
            list(pd_dco.columns),
        )

        # 9. VW_DELAY_CAUSES_BY_AIRLINE
        ora_dca = read_view("VW_DELAY_CAUSES_BY_AIRLINE")
        rows = []
        for code, grp in f.groupby("AIRLINE"):
            s = {c: grp[c].sum() for c in cause_cols}
            tc = sum(s.values())
            rows.append({
                "AIRLINE_CODE": code,
                "AIR_SYSTEM_MIN": s["AIR_SYSTEM_DELAY"],
                "SECURITY_MIN": s["SECURITY_DELAY"],
                "AIRLINE_MIN": s["AIRLINE_DELAY"],
                "LATE_AIRCRAFT_MIN": s["LATE_AIRCRAFT_DELAY"],
                "WEATHER_MIN": s["WEATHER_DELAY"],
                "TOTAL_CAUSE_MIN": tc,
                "AIR_SYSTEM_PCT": s["AIR_SYSTEM_DELAY"] * 100.0 / tc,
                "SECURITY_PCT": s["SECURITY_DELAY"] * 100.0 / tc,
                "AIRLINE_PCT": s["AIRLINE_DELAY"] * 100.0 / tc,
                "LATE_AIRCRAFT_PCT": s["LATE_AIRCRAFT_DELAY"] * 100.0 / tc,
                "WEATHER_PCT": s["WEATHER_DELAY"] * 100.0 / tc,
            })
        pd_dca = pd.DataFrame(rows)
        all_passed &= check_view(
            "VW_DELAY_CAUSES_BY_AIRLINE",
            ora_dca,
            pd_dca,
            ["AIRLINE_CODE"],
            [c for c in pd_dca.columns if c != "AIRLINE_CODE"],
        )

        # 10. VW_CANCELLATION_REASONS
        ora_cr = read_view("VW_CANCELLATION_REASONS")
        canc_f = f[f["IS_CANCELLED"] == True]
        pd_cr = (
            canc_f.groupby(["AIRLINE", "CANCELLATION_REASON"])
            .size()
            .reset_index(name="CANCELLED_FLIGHTS")
            .rename(columns={"AIRLINE": "AIRLINE_CODE", "CANCELLATION_REASON": "REASON_CODE"})
        )
        pd_cr["SHARE_WITHIN_AIRLINE_PCT"] = pd_cr["CANCELLED_FLIGHTS"] * 100.0 / pd_cr.groupby("AIRLINE_CODE")["CANCELLED_FLIGHTS"].transform("sum")
        pd_cr["SHARE_OVERALL_PCT"] = pd_cr["CANCELLED_FLIGHTS"] * 100.0 / pd_cr["CANCELLED_FLIGHTS"].sum()
        all_passed &= check_view(
            "VW_CANCELLATION_REASONS",
            ora_cr,
            pd_cr,
            ["AIRLINE_CODE", "REASON_CODE"],
            ["CANCELLED_FLIGHTS", "SHARE_WITHIN_AIRLINE_PCT", "SHARE_OVERALL_PCT"],
        )

        # 11. VW_ROUTE_KPIS, VW_TOP5_WORST_ROUTES, VW_TOP5_ROUTES_BY_CANCELLATION
        ora_rk = read_view("VW_ROUTE_KPIS")
        ora_t5w = read_view("VW_TOP5_WORST_ROUTES")
        ora_t5c = read_view("VW_TOP5_ROUTES_BY_CANCELLATION")

        rows = []
        for (orig, dest), grp in f.groupby(["ORIGIN_AIRPORT", "DESTINATION_AIRPORT"]):
            d = compute_kpis(grp)
            rows.append({
                "ORIGIN_AIRPORT": orig,
                "DESTINATION_AIRPORT": dest,
                "TOTAL_FLIGHTS": d["TOTAL_FLIGHTS"],
                "COMPLETED_FLIGHTS": d["COMPLETED_FLIGHTS"],
                "CANCELLED_FLIGHTS": d["CANCELLED_FLIGHTS"],
                "CANCELLATION_RATE_PCT": d["CANCELLATION_RATE_PCT"],
                "AVG_ARR_DELAY": d["AVG_ARR_DELAY"],
            })
        pd_all_routes = pd.DataFrame(rows)
        pd_rk = pd_all_routes[pd_all_routes["TOTAL_FLIGHTS"] >= 100].copy()
        pd_rk["WORST_DELAY_RANK"] = pd_rk["AVG_ARR_DELAY"].rank(method="min", ascending=False)
        all_passed &= check_view(
            "VW_ROUTE_KPIS",
            ora_rk,
            pd_rk,
            ["ORIGIN_AIRPORT", "DESTINATION_AIRPORT"],
            ["TOTAL_FLIGHTS", "COMPLETED_FLIGHTS", "CANCELLED_FLIGHTS", "CANCELLATION_RATE_PCT", "AVG_ARR_DELAY", "WORST_DELAY_RANK"],
        )

        pd_t5w = pd_all_routes[pd_all_routes["COMPLETED_FLIGHTS"] >= 100].sort_values("AVG_ARR_DELAY", ascending=False).head(5).copy()
        pd_t5w["DELAY_RANK"] = pd_t5w["AVG_ARR_DELAY"].rank(method="min", ascending=False)
        all_passed &= check_view(
            "VW_TOP5_WORST_ROUTES",
            ora_t5w,
            pd_t5w,
            ["ORIGIN_AIRPORT", "DESTINATION_AIRPORT"],
            ["TOTAL_FLIGHTS", "COMPLETED_FLIGHTS", "AVG_ARR_DELAY", "DELAY_RANK"],
        )

        pd_t5c = pd_all_routes[pd_all_routes["TOTAL_FLIGHTS"] >= 100].sort_values("CANCELLATION_RATE_PCT", ascending=False).head(5).copy()
        pd_t5c["CANCELLATION_RANK"] = pd_t5c["CANCELLATION_RATE_PCT"].rank(method="min", ascending=False)
        all_passed &= check_view(
            "VW_TOP5_ROUTES_BY_CANCELLATION",
            ora_t5c,
            pd_t5c,
            ["ORIGIN_AIRPORT", "DESTINATION_AIRPORT"],
            ["TOTAL_FLIGHTS", "CANCELLED_FLIGHTS", "CANCELLATION_RATE_PCT", "CANCELLATION_RANK"],
        )

        # Additional structural assertions
        assert ((ora_al["CANCELLATION_RATE_PCT"] >= 0) & (ora_al["CANCELLATION_RATE_PCT"] <= 100)).all()
        assert ((ora_al["ON_TIME_PCT"] >= 0) & (ora_al["ON_TIME_PCT"] <= 100)).all()
        cause_sum_pct = ora_dca[["AIR_SYSTEM_PCT", "SECURITY_PCT", "AIRLINE_PCT", "LATE_AIRCRAFT_PCT", "WEATHER_PCT"]].sum(axis=1)
        assert ((cause_sum_pct - 100.0).abs() <= TOL).all()
        assert ora_al["TOTAL_FLIGHTS"].sum() == ora_ov["TOTAL_FLIGHTS"].iloc[0]
        assert ora_mo["TOTAL_FLIGHTS"].sum() == ora_ov["TOTAL_FLIGHTS"].iloc[0]
        assert (ora_t5w["COMPLETED_FLIGHTS"] >= 100).all()
        assert (ora_t5c["TOTAL_FLIGHTS"] >= 100).all()
        print("[PASS] All structural & boundary assertions (0..100%, cause sums=100%, airline/month totals=overall, route thresholds>=100)")

    print("\nOVERALL KPI VERIFICATION:", "PASS" if all_passed else "FAIL")
    return 0 if all_passed else 1


if __name__ == "__main__":
    sys.exit(main())
