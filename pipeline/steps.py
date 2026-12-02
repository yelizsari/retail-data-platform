"""Pipeline adımlarının TEK tanımı.

Hem Airflow DAG'ı (`dags/retail_platform_dag.py`) hem yerel çalıştırıcı (`python -m pipeline.run`,
`make all`) bu listeyi kullanır; böylece yerelde çalışan akış ile orkestre edilen akış ayrışmaz.
Airflow kurulu olmadan da adım grafiği test edilebilir (tests/test_pipeline_graph.py).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class Step:
    task_id: str
    command: str
    upstream: tuple[str, ...] = field(default_factory=tuple)
    description: str = ""
    always_run: bool = False   # Airflow'da trigger_rule=all_done: önceki adım başarısız olsa da çalışır


def build_steps(scale: float = 0.1, seed: int = 42) -> list[Step]:
    py = "python"
    dbt = "dbt --no-use-colors"
    return [
        Step("extract_generate",
             f"{py} -m ingest.generate --scale {scale} --seed {seed} --out data/raw",
             description="Kaynak sistemi (churnsim, sabit commit) simüle et -> data/raw/*.parquet"),
        Step("load_raw",
             f"{py} -m ingest.load --src data/raw --db warehouse/retail.duckdb",
             upstream=("extract_generate",),
             description="Parquet -> DuckDB raw şeması + load_audit"),
        Step("dbt_deps", f"{dbt} deps --profiles-dir .",
             description="dbt paketleri (dbt_utils)"),
        Step("dbt_build", f"{dbt} build --profiles-dir . --full-refresh",
             upstream=("load_raw", "dbt_deps"),
             description="seed + staging -> core -> marts, her modelden sonra testleri"),
        Step("quality_report", f"{py} -m reporting.quality_report",
             upstream=("dbt_build",), always_run=True,
             description="run_results.json + ambar metrikleri -> reports/quality_report.md"),
    ]


def topological_order(steps: list[Step]) -> list[Step]:
    """Bağımlılıklara göre sıralı adımlar; döngü ya da bilinmeyen bağımlılıkta hata verir."""
    by_id = {s.task_id: s for s in steps}
    if len(by_id) != len(steps):
        raise ValueError("task_id'ler tekil olmalı")
    for s in steps:
        missing = set(s.upstream) - by_id.keys()
        if missing:
            raise ValueError(f"{s.task_id}: bilinmeyen upstream {missing}")
    ordered, done, visiting = [], set(), set()

    def visit(s: Step) -> None:
        if s.task_id in done:
            return
        if s.task_id in visiting:
            raise ValueError(f"döngü: {s.task_id}")
        visiting.add(s.task_id)
        for up in s.upstream:
            visit(by_id[up])
        visiting.discard(s.task_id)
        done.add(s.task_id)
        ordered.append(s)

    for s in steps:
        visit(s)
    return ordered
