import glob
import json
import os
import sys
import psycopg2


def get_conn():
    return psycopg2.connect(
        host=os.getenv("PG_HOST", "postgres"),
        port=int(os.getenv("PG_PORT", "5432")),
        dbname=os.getenv("TLC_DB", "nyc_tlc_db"),
        user=os.getenv("PG_USER", "airflow"),
        password=os.getenv("PG_PASSWORD", "airflow"),
    )


def find_single_csv(folder: str) -> str:
    matches = glob.glob(os.path.join(folder, "part-*.csv"))
    if not matches:
        raise FileNotFoundError(f"No part-*.csv found in {folder}")
    return matches[0]


def main() -> None:
    year_month = sys.argv[1] if len(sys.argv) > 1 else "2025-01"
    proc_dir = os.path.join(os.getenv("PROCESSED_DIR", "/opt/airflow/data/processed"), year_month)
    summary_path = os.path.join(proc_dir, "summary.json")

    daily_csv = find_single_csv(os.path.join(proc_dir, "daily_demand"))
    routes_csv = find_single_csv(os.path.join(proc_dir, "zone_routes"))
    payment_csv = find_single_csv(os.path.join(proc_dir, "payment_tipping"))

    raw_rows = 0
    clean_rows = 0
    if os.path.exists(summary_path):
        with open(summary_path, "r", encoding="utf-8") as f:
            s = json.load(f)
            raw_rows = int(s.get("raw_rows", 0))
            clean_rows = int(s.get("clean_rows", 0))

    conn = get_conn()
    try:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM agg_daily_demand WHERE year_month = %s", (year_month,))
            cur.execute("DELETE FROM agg_zone_routes WHERE year_month = %s", (year_month,))
            cur.execute("DELETE FROM agg_payment_tipping WHERE year_month = %s", (year_month,))

            with open(daily_csv, "r", encoding="utf-8") as f:
                cur.copy_expert(
                    """
                    COPY agg_daily_demand (
                        year_month, pickup_date, pickup_hour, borough,
                        trips, total_revenue, avg_fare, avg_distance, avg_duration_min, total_congestion_fee
                    ) FROM STDIN WITH (FORMAT CSV, HEADER TRUE)
                    """,
                    f,
                )

            with open(routes_csv, "r", encoding="utf-8") as f:
                cur.copy_expert(
                    """
                    COPY agg_zone_routes (
                        year_month, pu_borough, pu_zone, do_borough, do_zone,
                        trips, total_revenue, avg_fare, avg_distance
                    ) FROM STDIN WITH (FORMAT CSV, HEADER TRUE)
                    """,
                    f,
                )

            with open(payment_csv, "r", encoding="utf-8") as f:
                cur.copy_expert(
                    """
                    COPY agg_payment_tipping (
                        year_month, payment_type, is_congestion_trip,
                        trips, avg_fare, avg_tip, avg_tip_pct, total_congestion_fee
                    ) FROM STDIN WITH (FORMAT CSV, HEADER TRUE)
                    """,
                    f,
                )

            cur.execute(
                """
                INSERT INTO etl_loaded_months (year_month, raw_rows, clean_rows, loaded_at)
                VALUES (%s, %s, %s, CURRENT_TIMESTAMP)
                ON CONFLICT (year_month) DO UPDATE SET
                    raw_rows = EXCLUDED.raw_rows,
                    clean_rows = EXCLUDED.clean_rows,
                    loaded_at = CURRENT_TIMESTAMP
                """,
                (year_month, raw_rows, clean_rows),
            )

            cur.execute("SELECT COUNT(*) FROM agg_daily_demand WHERE year_month = %s", (year_month,))
            n_daily = cur.fetchone()[0]
            cur.execute("SELECT COUNT(*) FROM agg_zone_routes WHERE year_month = %s", (year_month,))
            n_routes = cur.fetchone()[0]
            cur.execute("SELECT COUNT(*) FROM agg_payment_tipping WHERE year_month = %s", (year_month,))
            n_pay = cur.fetchone()[0]

        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

    print(
        json.dumps(
            {
                "year_month": year_month,
                "loaded_agg_daily_demand": n_daily,
                "loaded_agg_zone_routes": n_routes,
                "loaded_agg_payment_tipping": n_pay,
            }
        )
    )


if __name__ == "__main__":
    main()
