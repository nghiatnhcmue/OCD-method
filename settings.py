from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path

for _k in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[_k] = "1"
sys.dont_write_bytecode = True

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

DATA = ROOT / "data"
DATA_EXTRA = ROOT / "data_extra"
RESULTS = ROOT / "results"
RAW = RESULTS / "raw"
LOGS = RESULTS / "logs"
TMP = RESULTS / "tmp"

TOOLS = ROOT / "tools"
CT_BINARY_DIR = TOOLS / "closed_trail_distance_binary"
JAVA = TOOLS / "java" / "jre" / "bin" / "java"
if not JAVA.exists():
    JAVA = Path(shutil.which("java") or "java")
CL1_JAR = TOOLS / "clusterone" / "cluster_one-1.0.jar"

# DOT-CCM (proposed, cấu hình v3 của bài) và 8 phương pháp so sánh
METHODS = {
    "proposed": "DOT-CCM",
    "wghac": "wGHAC",
    "oslom": "OSLOM",
    "slpa": "SLPA",
    "infomap": "Infomap",
    "bigclam": "BigCLAM",
    "danmf": "DANMF",
    "clusterone": "ClusterONE",
    "aslpaw": "ASLPAw",
}
EXTRA_METHODS = {
    "bigclam_k": "BigCLAM (K thật)",
    "danmf_k": "DANMF (K thật)",
    "proposed_v2": "DOT-CCM v2",
    "proposed_no_ot": "DOT-CCM không OT",
}
ALL_METHODS = {**METHODS, **EXTRA_METHODS}
TIME_LIMIT = 21600
WORKERS = 4


def preload_native_libs():
    import cdlib  # libgomp của hệ thống phải nạp trước bản đi kèm torch/POT


def _local_names():
    names = set()
    for p in ROOT.iterdir():
        if p.suffix == ".py":
            names.add(p.stem)
        elif p.is_dir() and (p / "__init__.py").exists():
            names.add(p.name)
    return names


def check_local_modules():
    names = _local_names()
    found = []
    for name, module in list(sys.modules.items()):
        f = getattr(module, "__file__", None)
        if f and name.split(".")[0] in names and ROOT not in Path(f).resolve().parents:
            found.append("%s (%s)" % (name, f))
    if found:
        raise RuntimeError("Có module nạp từ ngoài thư mục dự án: %s" % ", ".join(sorted(found)))
