"""Load adımı: manifest ile uyumsuz yükleme reddedilir, audit kaydı yazılır."""
import json

import duckdb
import pandas as pd
import pytest

from ingest.load import load


def _landing(tmp_path, n_rows=3, manifest_rows=None):
    src = tmp_path / "raw"
    src.mkdir()
    pd.DataFrame({"order_id": range(n_rows)}).to_parquet(src / "transactions.parquet")
    (src / "_manifest.json").write_text(json.dumps({
        "source": "test", "scale": 0.01, "seed": 1,
        "row_counts": {"transactions": n_rows if manifest_rows is None else manifest_rows},
    }))
    return src


def test_load_writes_raw_and_audit(tmp_path):
    db = tmp_path / "wh.duckdb"
    load(_landing(tmp_path), db)
    with duckdb.connect(str(db)) as con:
        assert con.execute("select count(*) from raw.transactions").fetchone()[0] == 3
        audit = con.execute("select table_name, manifest_rows, loaded_rows from raw.load_audit").fetchall()
    assert audit == [("transactions", 3, 3)]


def test_load_rejects_row_count_mismatch(tmp_path):
    db = tmp_path / "wh.duckdb"
    with pytest.raises(RuntimeError, match="manifest"):
        load(_landing(tmp_path, n_rows=3, manifest_rows=5), db)
    with duckdb.connect(str(db)) as con:  # işlem geri alındı: audit'e yarım kayıt düşmemeli
        assert con.execute("select count(*) from raw.load_audit").fetchone()[0] == 0


def test_reload_is_idempotent(tmp_path):
    db = tmp_path / "wh.duckdb"
    src = _landing(tmp_path)
    load(src, db)
    load(src, db)
    with duckdb.connect(str(db)) as con:
        assert con.execute("select count(*) from raw.transactions").fetchone()[0] == 3
        assert con.execute("select count(distinct load_id) from raw.load_audit").fetchone()[0] == 2
