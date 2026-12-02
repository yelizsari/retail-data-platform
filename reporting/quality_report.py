"""Veri kalitesi raporu: dbt test sonuçları + ambardan kalite metrikleri.

    python -m reporting.quality_report  ->  reports/quality_report.md (+ .json)

Çıkış kodu: dbt'de hata (error/fail) varsa 1. Uyarılar raporlanır ama akışı durdurmaz.
"""
from __future__ import annotations

import argparse
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import duckdb

METRICS = {
    "raw.transactions satır": "select count(*) from raw.transactions",
    "core.fct_transactions satır": "select count(*) from core.fct_transactions",
    "Müşteri sayısı": "select count(*) from core.dim_customer",
    "Doğum tarihi eksik (null) %": "select round(100 * avg((birth_date is null and not is_birth_date_placeholder)::int), 2) from core.dim_customer",
    "Doğum tarihi 1900-01-01 (placeholder) %": "select round(100 * avg(is_birth_date_placeholder::int), 2) from core.dim_customer",
    "Cinsiyet bilinmiyor %": "select round(100 * avg((gender = 'U')::int), 2) from core.dim_customer",
    "Kaynakta çakışan segment aralığı (düzeltildi)": "select count(*) filter (where is_overlap_corrected) from core.dim_customer_segment",
    "Segmenti çözülemeyen bireysel sipariş": "select count(*) from core.fct_transactions where segment_at_order = 'unknown'",
    "İade oranı (sipariş) %": "select round(100 * avg(is_returned::int), 2) from core.fct_transactions",
    "Ciro farkı raw - fact (TL)": "select cast((select sum(net_amount) from raw.transactions) - (select sum(net_amount) from core.fct_transactions) as decimal(18, 2))",
    "Veri aralığı": "select min(order_date) || ' → ' || max(order_date) from core.fct_transactions",
}


def build_report(project_dir: Path, db_path: Path) -> tuple[str, dict, bool]:
    run_results = json.loads((project_dir / "target" / "run_results.json").read_text())
    results = run_results["results"]
    status = Counter(r["status"] for r in results)
    tests = [r for r in results if r["unique_id"].startswith("test.")]
    test_status = Counter(r["status"] for r in tests)
    problems = [r for r in tests if r["status"] in ("fail", "error", "warn")]
    ok = not any(r["status"] in ("fail", "error") for r in results)

    metrics, load = {}, []
    with duckdb.connect(str(db_path), read_only=True) as con:
        for name, sql in METRICS.items():
            try:
                metrics[name] = con.execute(sql).fetchone()[0]
            except duckdb.Error as exc:  # model kurulamadıysa rapor yine üretilsin
                metrics[name] = f"hata: {exc.__class__.__name__}"
        load = con.execute("""
            select table_name, manifest_rows, loaded_rows, source, scale, loaded_at
            from raw.load_audit qualify row_number() over (partition by table_name order by loaded_at desc) = 1
            order by table_name
        """).fetchall()

    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    lines = [
        "# Veri Kalitesi Raporu",
        "",
        f"_Oluşturulma: {now} · dbt {run_results['metadata']['dbt_version']} · "
        f"durum: **{'BAŞARILI' if ok else 'BAŞARISIZ'}**_",
        "",
        "## dbt build özeti",
        "",
        "| | adet |", "|---|---:|",
        *[f"| {k} | {v} |" for k, v in sorted(status.items())],
        "",
        f"Testler: {len(tests)} toplam — " + ", ".join(f"{k}: {v}" for k, v in sorted(test_status.items())),
        "",
        "## Uyarı / hata veren testler",
        "",
    ]
    if problems:
        lines += ["| test | durum | satır |", "|---|---|---:|"]
        lines += [f"| `{r['unique_id'].split('.')[2]}` | {r['status']} | {r.get('failures') or 0} |" for r in problems]
    else:
        lines.append("Yok.")
    lines += ["", "## Yükleme denetimi (raw.load_audit, son yükleme)", "",
              "| tablo | manifest | yüklenen | kaynak | ölçek |", "|---|---:|---:|---|---:|"]
    lines += [f"| {t} | {m:,} | {l:,} | {s} | {sc} |" for t, m, l, s, sc, _ in load]
    lines += ["", "## Kalite metrikleri", "", "| metrik | değer |", "|---|---:|"]
    lines += [f"| {k} | {v:,} |" if isinstance(v, int) else f"| {k} | {v} |" for k, v in metrics.items()]
    summary = {
        "generated_at": now, "ok": ok, "node_status": dict(status), "test_status": dict(test_status),
        "problems": [{"test": r["unique_id"], "status": r["status"], "failures": r.get("failures")} for r in problems],
        "metrics": {k: (float(v) if hasattr(v, "__float__") and not isinstance(v, (int, str)) else v)
                    for k, v in metrics.items()},
    }
    return "\n".join(lines) + "\n", summary, ok


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--project-dir", default=".")
    ap.add_argument("--db", default="warehouse/retail.duckdb")
    ap.add_argument("--out", default="reports")
    args = ap.parse_args(argv)

    md, summary, ok = build_report(Path(args.project_dir), Path(args.db))
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "quality_report.md").write_text(md)
    (out / "quality_report.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False, default=str))
    print(md)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
