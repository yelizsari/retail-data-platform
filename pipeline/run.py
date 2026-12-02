"""Pipeline'ı Airflow olmadan, DAG ile aynı adımlar ve sırayla çalıştır.

    python -m pipeline.run --scale 0.05
    python -m pipeline.run --only dbt_build quality_report
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
import time
from pathlib import Path

from pipeline.steps import PROJECT_DIR, build_steps, topological_order


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--scale", type=float, default=float(os.environ.get("SCALE", 0.1)))
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--only", nargs="*", help="sadece bu adımlar")
    args = ap.parse_args(argv)

    # Komutlar venv'deki python/dbt'yi kullanmalı (make venv dışından çağrılsa bile)
    env = os.environ.copy()
    env["PATH"] = str(Path(sys.executable).parent) + os.pathsep + env.get("PATH", "")

    failed: list[str] = []
    t_all = time.time()
    for step in topological_order(build_steps(args.scale, args.seed)):
        if args.only and step.task_id not in args.only:
            continue
        if failed and not step.always_run:
            print(f"--- {step.task_id}: ATLANDI (önceki adım başarısız)")
            continue
        print(f"\n=== {step.task_id}: {step.description}\n$ {step.command}", flush=True)
        t0 = time.time()
        rc = subprocess.run(step.command, shell=True, cwd=PROJECT_DIR, env=env).returncode
        print(f"=== {step.task_id}: {'OK' if rc == 0 else f'HATA (rc={rc})'} ({time.time() - t0:.1f} sn)")
        if rc != 0:
            failed.append(step.task_id)

    print(f"\nToplam süre: {time.time() - t_all:.1f} sn")
    if failed:
        print(f"Başarısız adımlar: {', '.join(failed)}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
