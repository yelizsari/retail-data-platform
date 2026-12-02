"""Adım grafiği (DAG'ın da kaynağı) Airflow olmadan test edilir."""
import pytest

from pipeline.steps import Step, build_steps, topological_order


def test_expected_tasks_and_dependencies():
    steps = {s.task_id: s for s in build_steps()}
    assert set(steps) == {"extract_generate", "load_raw", "dbt_deps", "dbt_build", "quality_report"}
    assert steps["load_raw"].upstream == ("extract_generate",)
    assert set(steps["dbt_build"].upstream) == {"load_raw", "dbt_deps"}
    assert steps["quality_report"].upstream == ("dbt_build",)


def test_order_is_valid():
    order = [s.task_id for s in topological_order(build_steps())]
    assert order.index("extract_generate") < order.index("load_raw") < order.index("dbt_build")
    assert order.index("dbt_deps") < order.index("dbt_build") < order.index("quality_report")
    assert order[-1] == "quality_report"


def test_quality_report_runs_even_if_build_fails():
    steps = {s.task_id: s for s in build_steps()}
    assert steps["quality_report"].always_run
    assert not steps["dbt_build"].always_run


def test_dbt_build_runs_tests_not_only_models():
    cmd = {s.task_id: s for s in build_steps()}["dbt_build"].command
    assert " build " in f" {cmd} "  # `dbt build` = run + test (+ seed)


def test_scale_is_passed_to_generator():
    cmd = {s.task_id: s for s in build_steps(scale=0.01)}["extract_generate"].command
    assert "--scale 0.01" in cmd


def test_cycle_is_detected():
    with pytest.raises(ValueError, match="döngü"):
        topological_order([Step("a", "true", ("b",)), Step("b", "true", ("a",))])


def test_unknown_upstream_is_detected():
    with pytest.raises(ValueError, match="bilinmeyen"):
        topological_order([Step("a", "true", ("yok",))])
