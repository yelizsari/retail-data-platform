"""Landing alanındaki parquet dosyalarını DuckDB ambarının `raw` şemasına yükle.

    python -m ingest.load --src data/raw --db warehouse/retail.duckdb

Ham katman kaynağın birebir kopyasıdır (dönüşüm yok). Her yükleme `raw.load_audit`
tablosuna bir satır ekler: dbt'deki satır sayısı testleri bu kayda karşı kontrol edilir.
"""
from __future__ import annotations

import argparse
import json
import uuid
from datetime import datetime, timezone
from pathlib import Path

import duckdb


def load(src: Path, db: Path) -> str:
    manifest = json.loads((src / "_manifest.json").read_text())
    db.parent.mkdir(parents=True, exist_ok=True)
    load_id = uuid.uuid4().hex[:12]
    loaded_at = datetime.now(timezone.utc).replace(tzinfo=None)

    con = duckdb.connect(str(db))
    try:
        con.execute("create schema if not exists raw")
        con.execute("""
            create table if not exists raw.load_audit (
                load_id varchar, table_name varchar, source varchar, scale double, seed integer,
                manifest_rows bigint, loaded_rows bigint, loaded_at timestamp)
        """)
        con.execute("begin")
        for name, expected in manifest["row_counts"].items():
            path = (src / f"{name}.parquet").as_posix()
            con.execute(f"create or replace table raw.{name} as select * from read_parquet('{path}')")
            loaded = con.execute(f"select count(*) from raw.{name}").fetchone()[0]
            if loaded != expected:
                raise RuntimeError(f"{name}: manifest {expected} satır, yüklenen {loaded}")
            con.execute(
                "insert into raw.load_audit values (?, ?, ?, ?, ?, ?, ?, ?)",
                [load_id, name, manifest["source"], manifest["scale"], manifest["seed"],
                 expected, loaded, loaded_at],
            )
            print(f"  raw.{name:<18} {loaded:>10,} satır")
        con.execute("commit")
    except Exception:
        con.execute("rollback")
        raise
    finally:
        con.close()
    print(f"yükleme tamam: load_id={load_id}")
    return load_id


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--src", default="data/raw")
    ap.add_argument("--db", default="warehouse/retail.duckdb")
    args = ap.parse_args(argv)
    load(Path(args.src), Path(args.db))


if __name__ == "__main__":
    main()
