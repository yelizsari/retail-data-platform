"""Kaynak sistemi simüle et ve ham çıktıyı parquet olarak "landing" alanına bırak.

    python -m ingest.generate --scale 0.05 --out data/raw
"""
from __future__ import annotations

import argparse
import json
import time
from datetime import datetime, timezone
from pathlib import Path

from ingest.simulator_source import import_churnsim

# Ambara alınan tablolar. `_truth` simülatörün gizli parametreleridir; bir kaynak sistemde
# bulunmayacağı için bilinçli olarak dışarıda bırakılır.
SOURCE_TABLES = ["customers", "stores", "transactions", "segment_history", "segment_thresholds"]


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--scale", type=float, default=0.1)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--out", default="data/raw")
    args = ap.parse_args(argv)

    churnsim, version = import_churnsim()
    t0 = time.time()
    tables = churnsim.simulate(churnsim.Config(scale=args.scale, seed=args.seed), verbose=False)
    print(f"simülasyon ({version}, scale={args.scale}): {time.time() - t0:.1f} sn")

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    counts = {}
    for name in SOURCE_TABLES:
        df = tables[name]
        df.to_parquet(out / f"{name}.parquet", index=False)
        counts[name] = len(df)
        print(f"  {name:>18}: {len(df):>10,} satır")

    manifest = {
        "source": version,
        "scale": args.scale,
        "seed": args.seed,
        "extracted_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "row_counts": counts,
    }
    (out / "_manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
