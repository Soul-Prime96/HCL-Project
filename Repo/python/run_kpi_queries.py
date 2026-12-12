"""Create/replace all Phase 3 KPI views in Oracle and export each view to outputs/kpi/*.csv."""

import os
import sys
import oracledb
import pandas as pd
from dotenv import load_dotenv


VIEWS = [
    "VW_KPI_OVERALL",
    "VW_KPI_BY_AIRLINE",
    "VW_KPI_BY_ORIGIN_AIRPORT",
    "VW_KPI_BY_DEST_AIRPORT",
    "VW_KPI_BY_MONTH",
    "VW_KPI_BY_AIRLINE_MONTH",
    "VW_KPI_BY_DAY_OF_WEEK",
    "VW_DELAY_CAUSES_OVERALL",
    "VW_DELAY_CAUSES_BY_AIRLINE",
    "VW_CANCELLATION_REASONS",
    "VW_ROUTE_KPIS",
    "VW_TOP5_WORST_ROUTES",
    "VW_TOP5_ROUTES_BY_CANCELLATION",
]


def run_sql_file(cur: oracledb.Cursor, filepath: str) -> None:
    with open(filepath, "r", encoding="utf-8") as f:
        lines = [line for line in f if not line.strip().startswith("--")]
    sql_text = "\n".join(lines)
    statements = [s.strip() for s in sql_text.split(";") if s.strip()]
    for stmt in statements:
        cur.execute(stmt)


def main() -> int:
    load_dotenv()
    user = os.getenv("ORA_USER")
    password = os.getenv("ORA_PASSWORD")
    dsn = os.getenv("ORA_DSN")

    if not user or not password or not dsn:
        print("ERROR: Missing ORA_USER, ORA_PASSWORD, or ORA_DSN in .env")
        return 1

    os.makedirs("outputs/kpi", exist_ok=True)

    try:
        with oracledb.connect(user=user, password=password, dsn=dsn) as conn:
            with conn.cursor() as cur:
                print("Executing sql/03_kpi_views.sql...")
                run_sql_file(cur, "sql/03_kpi_views.sql")
                conn.commit()
                print(f"Created/replaced {len(VIEWS)} views.")

                for view_name in VIEWS:
                    cur.execute(f"SELECT * FROM {view_name}")
                    cols = [desc[0] for desc in cur.description]
                    rows = cur.fetchall()
                    df = pd.DataFrame(rows, columns=cols)
                    out_path = f"outputs/kpi/{view_name}.csv"
                    df.to_csv(out_path, index=False, encoding="utf-8")
                    print(f"  Exported {view_name}: {len(df):,} rows -> {out_path}")

        print("\nAll KPI views created and exported successfully.")
        return 0
    except oracledb.Error as err:
        print(f"ORACLE ERROR: {err}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
