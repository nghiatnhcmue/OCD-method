from __future__ import annotations

import argparse

import settings as S
from bench import datasets, runner

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Chạy một phương pháp trên một bộ dữ liệu, ghi results/raw/<bộ>/<phương pháp>/")
    ap.add_argument("method", choices=sorted(S.ALL_METHODS))
    ap.add_argument("dataset", choices=datasets.ALL + (datasets.APPS,))
    ap.add_argument("networks", nargs="*", help="net_id (mặc định: mọi mạng của bộ)")
    ap.add_argument("--workers", type=int, default=S.WORKERS)
    ap.add_argument("--time-limit", type=int, default=S.TIME_LIMIT, help="giây cho một mạng")
    ap.add_argument("--rerun", action="store_true", help="chạy lại cả mạng đã có kết quả ok")
    a = ap.parse_args()
    runner.run_dataset(a.method, a.dataset, a.networks, a.workers, a.time_limit, a.rerun)
