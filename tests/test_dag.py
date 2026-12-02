"""Airflow DAG'ının import edilebildiğini ve yapısını doğrular. Airflow kurulu değilse atlanır
(yerel geliştirme için Airflow gerekmez; CI'da ayrı bir job Airflow kurup bu testi koşar)."""
import importlib.util
from pathlib import Path

import pytest

pytest.importorskip("airflow")

DAG_FILE = Path(__file__).resolve().parents[1] / "dags" / "retail_platform_dag.py"


@pytest.fixture(scope="module")
def dag():
    # DAG dosyasını Airflow'un yapacağı gibi modül olarak yükle (DagBag API'si 2.x/3.x arasında
    # değiştiği için doğrudan import sürümden bağımsız ve metadata DB gerektirmiyor).
    spec = importlib.util.spec_from_file_location("retail_platform_dag", DAG_FILE)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.dag


def test_dag_loaded(dag):
    assert dag.dag_id == "retail_data_platform"
    assert dag.catchup is False


def test_tasks(dag):
    assert set(dag.task_ids) == {"extract_generate", "load_raw", "dbt_deps", "dbt_build", "quality_report"}


def test_dependencies(dag):
    up = {t.task_id: set(t.upstream_task_ids) for t in dag.tasks}
    assert up["extract_generate"] == set()
    assert up["load_raw"] == {"extract_generate"}
    assert up["dbt_build"] == {"load_raw", "dbt_deps"}
    assert up["quality_report"] == {"dbt_build"}


def test_quality_report_trigger_rule(dag):
    trigger_rule = dag.get_task("quality_report").trigger_rule
    assert getattr(trigger_rule, "value", trigger_rule) == "all_done"
