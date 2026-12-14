"""Step 0: Oracle connectivity check using oracledb in thin mode."""

import os
import sys
import oracledb
from dotenv import load_dotenv


def main() -> int:
    load_dotenv()
    user = os.getenv("ORA_USER")
    password = os.getenv("ORA_PASSWORD")
    dsn = os.getenv("ORA_DSN")

    if not user or not password or not dsn:
        print("ERROR: Missing ORA_USER, ORA_PASSWORD, or ORA_DSN in .env")
        return 1

    try:
        with oracledb.connect(user=user, password=password, dsn=dsn) as conn:
            print(f"Connected! Database version: {conn.version}")
            with conn.cursor() as cur:
                cur.execute("SELECT USER FROM DUAL")
                current_user = cur.fetchone()[0]
                print(f"Current user: {current_user}")

                # Create tiny test table, insert, read back, and drop
                cur.execute(
                    "CREATE TABLE phase2_conn_test (id NUMBER(5), msg VARCHAR2(50))"
                )
                cur.execute(
                    "INSERT INTO phase2_conn_test (id, msg) VALUES (:1, :2)",
                    [1, "hello oracle"],
                )
                conn.commit()
                cur.execute("SELECT id, msg FROM phase2_conn_test")
                row = cur.fetchone()
                print(f"Test table readback: {row}")
                cur.execute("DROP TABLE phase2_conn_test PURGE")
                print("Test table dropped cleanly.")
        return 0
    except oracledb.Error as err:
        print(f"ORACLE CONNECTION ERROR: {err}")
        print(
            "Likely causes: listener not running, wrong service name (e.g. FREEPDB1), "
            "wrong password, locked account, or missing privileges."
        )
        return 1


if __name__ == "__main__":
    sys.exit(main())
