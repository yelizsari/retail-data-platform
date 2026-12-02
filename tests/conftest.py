import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

WAREHOUSE = ROOT / "warehouse" / "retail.duckdb"


@pytest.fixture(scope="session")
def warehouse():
    """Kurulmuş ambara salt-okunur bağlantı. Ambar yoksa (make all çalışmadıysa) testler atlanır."""
    duckdb = pytest.importorskip("duckdb")
    if not WAREHOUSE.exists():
        pytest.skip("warehouse/retail.duckdb yok — önce `make all` çalıştırın")
    con = duckdb.connect(str(WAREHOUSE), read_only=True)
    yield con
    con.close()
