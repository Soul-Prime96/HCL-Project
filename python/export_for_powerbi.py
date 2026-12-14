"""Phase 4 prep: Export Oracle star schema tables and summary views to outputs/powerbi/."""

import os
import sys
import oracledb
import pandas as pd
from dotenv import load_dotenv


OBJECTS = [
    "FACT_FLIGHTS",
    "DIM_DATE",
    "DIM_AIRLINE",
    "DIM_AIRPORT",
    "DIM_CANCELLATION_REASON",
    "VW_KPI_OVERALL",
    "VW_TOP5_WORST_ROUTES",
    "VW_TOP5_ROUTES_BY_CANCELLATION",
    "VW_DELAY_CAUSES_OVERALL",
]


def main() -> int:
    load_dotenv()
    user = os.getenv("ORA_USER")
    password = os.getenv("ORA_PASSWORD")
    dsn = os.getenv("ORA_DSN")

    if not user or not password or not dsn:
        print("ERROR: Missing ORA_USER, ORA_PASSWORD, or ORA_DSN in .env")
        return 1

    os.makedirs("outputs/powerbi", exist_ok=True)
    os.makedirs("docs", exist_ok=True)

    doc_lines = [
        "# Power BI Exported Columns & Data Types",
        "",
        "Exact column names and Oracle/Pandas data types for all files in `outputs/powerbi/`.",
        "",
    ]

    all_ok = True

    try:
        with oracledb.connect(user=user, password=password, dsn=dsn) as conn:
            with conn.cursor() as cur:
                for obj in OBJECTS:
                    cur.execute(f"SELECT COUNT(*) FROM {obj}")
                    db_count = cur.fetchone()[0]

                    cur.execute(f"SELECT * FROM {obj}")
                    cols = [desc[0] for desc in cur.description]
                    ora_types = [str(desc[1]).replace("<DbType ", "").replace(">", "") for desc in cur.description]
                    rows = cur.fetchall()

                    df = pd.DataFrame(rows, columns=cols)

                    # Format DATE columns as YYYY-MM-DD (keep TIMESTAMP columns as ISO)
                    for col, otype in zip(cols, ora_types):
                        if "DATE" in otype and "TIMESTAMP" not in otype:
                            df[col] = pd.to_datetime(df[col]).dt.strftime("%Y-%m-%d")

                    out_path = f"outputs/powerbi/{obj}.csv"
                    df.to_csv(out_path, index=False, encoding="utf-8", na_rep="")

                    csv_count = len(df)
                    match = csv_count == db_count
                    all_ok &= match
                    status = "PASS" if match else "FAIL"
                    print(f"[{status}] {obj}: exported={csv_count:,} rows, db={db_count:,} rows -> {out_path}")

                    doc_lines.append(f"## `{obj}.csv` ({csv_count:,} rows)")
                    doc_lines.append("| Column | Oracle Type |")
                    doc_lines.append("|---|---|")
                    for col, otype in zip(cols, ora_types):
                        doc_lines.append(f"| `{col}` | `{otype}` |")
                    doc_lines.append("")

        with open("docs/powerbi_columns.md", "w", encoding="utf-8") as f:
            f.write("\n".join(doc_lines))
        print("Wrote docs/powerbi_columns.md")

        print("\nOVERALL EXPORT VERIFICATION:", "PASS" if all_ok else "FAIL")
        return 0 if all_ok else 1
    except oracledb.Error as err:
        print(f"ORACLE ERROR: {err}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
