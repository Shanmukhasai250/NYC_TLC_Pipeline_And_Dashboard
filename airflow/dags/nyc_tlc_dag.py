from datetime import date, datetime, timedelta
import os
import subprocess
import psycopg2
from airflow import DAG
from airflow.operators.python import PythonOperator

SCRIPTS_DIR = "/opt/airflow/scripts"


def next_year_month(ym: str) -> str:
    year, month = map(int, ym.split("-"))
    if month == 12:
        return f"{year + 1}-01"
    return f"{year}-{month + 1:02d}"


def current_year_month() -> str:
    today = date.today()
    return f"{today.year:04d}-{today.month:02d}"


def iter_months(start_ym: str, end_ym: str) -> list[str]:
    months = []
    cur = start_ym
    while cur <= end_ym:
        months.append(cur)
        cur = next_year_month(cur)
    return months


def get_candidate_months(explicit_ym: str | None = None) -> list[str]:
    if explicit_ym:
        return [explicit_ym]

    conn = psycopg2.connect(
        host=os.getenv("PG_HOST", "postgres"),
        port=int(os.getenv("PG_PORT", "5432")),
        dbname=os.getenv("TLC_DB", "nyc_tlc_db"),
        user=os.getenv("PG_USER", "airflow"),
        password=os.getenv("PG_PASSWORD", "airflow"),
    )
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT MAX(year_month) FROM etl_loaded_months")
            latest = cur.fetchone()[0]
    finally:
        conn.close()

    start_ym = next_year_month(latest) if latest else "2025-01"
    end_ym = current_year_month()
    return iter_months(start_ym, end_ym) if start_ym <= end_ym else []


def sync_missing_months(**context) -> None:
    conf = (context.get("dag_run").conf if context.get("dag_run") else None) or {}
    explicit_ym = conf.get("year_month")
    candidates = get_candidate_months(explicit_ym)

    if not candidates:
        print("No candidate months to check.")
        return

    loaded_any = False
    for ym in candidates:
        check = subprocess.run(
            ["python", f"{SCRIPTS_DIR}/01_check_and_download.py", ym],
            capture_output=True,
            text=True,
            check=True,
        )
        print(f"[{ym}] {check.stdout.strip()}")

        if "READY:" not in check.stdout:
            print(f"[{ym}] Not published yet; stopping catch-up loop.")
            break

        subprocess.run(
            ["python", f"{SCRIPTS_DIR}/02_spark_transform.py", ym],
            check=True,
        )
        subprocess.run(
            ["python", f"{SCRIPTS_DIR}/03_load_postgres.py", ym],
            check=True,
        )
        loaded_any = True

    if not loaded_any:
        print("No new months loaded during this poll.")


default_args = {
    "owner": "shanmukha",
    "retries": 1,
    "retry_delay": timedelta(minutes=2),
}

with DAG(
    dag_id="nyc_tlc_live_mobility_pipeline",
    default_args=default_args,
    description="Polls NYC TLC feed for all missing months, transforms via PySpark, and loads Postgres",
    start_date=datetime(2025, 1, 1),
    schedule="0 */12 * * *",
    catchup=False,
    max_active_runs=1,
    tags=["nyc-tlc", "pyspark", "airflow", "postgres"],
) as dag:
    sync_task = PythonOperator(
        task_id="sync_missing_months",
        python_callable=sync_missing_months,
    )
