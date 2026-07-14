from airflow import DAG
from airflow.operators.bash import BashOperator
from datetime import datetime, timedelta

default_args = {
    "owner": "aniruddh",
    "depends_on_past": False,
    "retries": 2,
    "retry_delay": timedelta(minutes=2),
}

with DAG(
    dag_id="airpulse_pipeline",
    default_args=default_args,
    start_date=datetime(2025, 1, 1),
    schedule="@daily",
    catchup=False,
    tags=["airpulse"],
) as dag:

    extract_task = BashOperator(
        task_id="extract_data",
        bash_command="""
        cd /app &&
        python scripts/extract.py
        """
    )

    load_task = BashOperator(
        task_id="load_data",
        bash_command="""
        cd /app &&
        python scripts/load.py
        """
    )

    dbt_run_task = BashOperator(
        task_id="dbt_run",
        bash_command="""
        cd /app/airpulse_dbt &&
        dbt run --profiles-dir .
        """
    )

    dbt_test_task = BashOperator(
        task_id="dbt_test",
        bash_command="""
        cd /app/airpulse_dbt &&
        dbt test --profiles-dir .
        """
    )

    extract_task >> load_task >> dbt_run_task >> dbt_test_task