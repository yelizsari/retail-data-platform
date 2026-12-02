"""Airflow DAG: veri üret/yükle -> dbt build (run + test) -> kalite raporu.

Görevler ve bağımlılıklar `pipeline/steps.py`'den gelir (yerel `make all` ile aynı tanım).
Airflow 2.x ve 3.x ile uyumludur. Proje klasörü `RETAIL_PLATFORM_DIR` ile değiştirilebilir.
"""
from __future__ import annotations

import os
import sys
from datetime import datetime, timedelta
from pathlib import Path

PROJECT_DIR = Path(os.environ.get("RETAIL_PLATFORM_DIR", Path(__file__).resolve().parents[1]))
if str(PROJECT_DIR) not in sys.path:
    sys.path.insert(0, str(PROJECT_DIR))

from pipeline.steps import build_steps  # noqa: E402

try:  # Airflow 3
    from airflow.providers.standard.operators.bash import BashOperator
    from airflow.sdk import DAG
except ImportError:  # Airflow 2
    from airflow import DAG
    from airflow.operators.bash import BashOperator

DAG_ID = "retail_data_platform"
SCALE = float(os.environ.get("RETAIL_PLATFORM_SCALE", 0.1))

with DAG(
    dag_id=DAG_ID,
    description="Perakende veri ambarı: churnsim -> DuckDB raw -> dbt (staging/core/marts) -> kalite raporu",
    schedule="@daily",
    start_date=datetime(2026, 1, 1),
    catchup=False,
    max_active_runs=1,
    default_args={"retries": 1, "retry_delay": timedelta(minutes=5)},
    tags=["retail", "dbt", "duckdb", "portfolio"],
) as dag:
    tasks = {}
    for step in build_steps(scale=SCALE):
        tasks[step.task_id] = BashOperator(
            task_id=step.task_id,
            bash_command=step.command,
            cwd=str(PROJECT_DIR),
            trigger_rule="all_done" if step.always_run else "all_success",
            doc_md=step.description,
        )
    for step in build_steps(scale=SCALE):
        for up in step.upstream:
            tasks[up] >> tasks[step.task_id]
