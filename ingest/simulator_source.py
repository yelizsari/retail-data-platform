"""Kaynak sistem: yelizsari/retail-churn-model içindeki `churnsim` simülatörü.

Simülatör bir paket olarak yayınlanmadığı için (pyproject yok) pip ile kurulamıyor.
Bunun yerine depo, SABİT bir commit'te ve yalnızca `churnsim/` klasörü olacak şekilde
(sparse checkout) `.cache/` altına klonlanır. Böylece:

* bu depo kardeş projeye kod kopyalamadan bağımlı olur (tek doğruluk kaynağı),
* commit sabit olduğu için aynı seed + ölçek = birebir aynı veri (tekrarlanabilir),
* ağ yoksa `CHURNSIM_PATH` ile yerel bir kopya gösterilebilir.
"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

REPO_URL = "https://github.com/yelizsari/retail-churn-model.git"
PINNED_COMMIT = "196fc1e93e5bb177285f784d1ba6ec670960fd81"
CACHE_DIR = Path(__file__).resolve().parents[1] / ".cache" / "retail-churn-model"


def _git(*args: str, cwd: Path | None = None) -> str:
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


def ensure_simulator() -> tuple[Path, str]:
    """`churnsim` paketini içeren klasörü döndürür (ve hangi sürüm olduğunu)."""
    local = os.environ.get("CHURNSIM_PATH")
    if local:
        path = Path(local).expanduser().resolve()
        if not (path / "churnsim").is_dir():
            raise FileNotFoundError(f"CHURNSIM_PATH={path} içinde churnsim/ yok")
        return path, f"local:{path}"

    if not (CACHE_DIR / ".git").exists():
        CACHE_DIR.parent.mkdir(parents=True, exist_ok=True)
        _git("clone", "--quiet", "--filter=blob:none", "--no-checkout", REPO_URL, str(CACHE_DIR))
        _git("sparse-checkout", "set", "--no-cone", "/churnsim/", cwd=CACHE_DIR)
    checked_out = (CACHE_DIR / "churnsim").is_dir() and _git("rev-parse", "HEAD", cwd=CACHE_DIR)
    if checked_out != PINNED_COMMIT:
        _git("fetch", "--quiet", "origin", PINNED_COMMIT, cwd=CACHE_DIR)
        _git("checkout", "--quiet", PINNED_COMMIT, cwd=CACHE_DIR)
    return CACHE_DIR, f"{REPO_URL}@{PINNED_COMMIT[:7]}"


def import_churnsim():
    path, version = ensure_simulator()
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))
    import churnsim  # noqa: E402

    return churnsim, version
