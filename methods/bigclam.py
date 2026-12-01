from __future__ import annotations

from methods._baseline import run_baseline

USES_WEIGHTS = False


def run(g):
    info = {}
    return run_baseline("BigCLAM", g, {}, info), info
