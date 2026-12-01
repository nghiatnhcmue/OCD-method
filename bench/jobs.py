from __future__ import annotations

import json
import os
import queue
import signal
import subprocess
import sys
import threading
import time
from collections import deque
from pathlib import Path

import settings as S


def write_json(path, obj):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(obj, indent=1, ensure_ascii=False, default=float))
    tmp.replace(path)


def read_ok(path):
    try:
        x = json.loads(Path(path).read_text())
    except (OSError, ValueError):
        return None
    return x if x.get("status") == "ok" else None


def clock():
    # perf_counter trong WSL chạy nhanh 2-5%, nên dùng CLOCK_MONOTONIC_RAW
    return time.clock_gettime(time.CLOCK_MONOTONIC_RAW)


def _call(argv, log, time_limit):
    log.parent.mkdir(parents=True, exist_ok=True)
    with log.open("w") as fh:
        p = subprocess.Popen(argv, stdout=fh, stderr=subprocess.STDOUT, start_new_session=True, cwd=str(S.ROOT))
        try:
            return p.wait(timeout=time_limit)
        except subprocess.TimeoutExpired:
            try:
                os.killpg(p.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            p.wait()
            return 124


# Chạy mỗi việc bằng "python3 -m <module> one <tham số>" trong tiến trình riêng, có giới hạn giờ.
# heavy: việc nặng, chỉ large_workers tiến trình đầu nhận. cores: các cặp nhân gắn bằng taskset (đo thời gian).
def run(module, jobs, *, workers, name, log_of, time_limit=None, heavy=None, large_workers=1, cores=None,
        on_fail=None):
    jobs = [tuple(str(x) for x in j) for j in jobs]
    is_heavy = heavy or (lambda j: False)
    heavy_q = deque(j for j in jobs if is_heavy(j))
    light_q = deque(j for j in jobs if not is_heavy(j))
    n_heavy = max(1, min(large_workers, workers)) if heavy_q else 0
    free = queue.Queue()
    for c in cores or []:
        free.put(c)
    lock = threading.Lock()
    rcs = []
    progress = S.LOGS / ("%s.txt" % name)
    progress.parent.mkdir(parents=True, exist_ok=True)

    def note(text):
        with lock, progress.open("a") as fh:
            fh.write("%s %s\n" % (time.strftime("%Y-%m-%d %H:%M:%S"), text))

    def one(job):
        argv = [sys.executable, "-m", module, "one", *job]
        pair = free.get() if cores else None
        if pair:
            argv = ["taskset", "-c", "%d,%d" % pair] + argv + ["%d,%d" % pair]
        t0 = time.time()
        try:
            rc = _call(argv, log_of(job), time_limit)
        finally:
            if pair:
                free.put(pair)
        seconds = time.time() - t0
        if rc != 0 and on_fail:
            on_fail(job, rc, seconds)
        note("rc=%d s=%d %s" % (rc, seconds, " ".join(job)))
        return rc

    def worker(takes_heavy):
        while True:
            with lock:
                if takes_heavy and heavy_q:
                    job = heavy_q.popleft()
                elif light_q:
                    job = light_q.popleft()
                else:
                    return
            rc = one(job)
            with lock:
                rcs.append(rc)

    workers = min(workers, len(cores)) if cores else workers
    note("START %s jobs=%d workers=%d time_limit=%s" % (module, len(jobs), workers, time_limit))
    print("%s: %d việc, %d tiến trình" % (module, len(jobs), workers), flush=True)
    threads = [threading.Thread(target=worker, args=(i < n_heavy,)) for i in range(workers)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    print("Xong: %d ok, %d quá giờ, %d lỗi" % (rcs.count(0), rcs.count(124), len(rcs) - rcs.count(0) - rcs.count(124)))
    return rcs


def failure(path, rc, seconds, time_limit, **fields):
    # lượt chạy lại thất bại không ghi đè kết quả ok đã có
    if not read_ok(path):
        write_json(path, dict(fields, status="timeout" if rc == 124 else "error", exit_code=rc, time_limit=time_limit,
                              seconds=seconds))
