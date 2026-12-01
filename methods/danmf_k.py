from __future__ import annotations

from methods._baseline import run_baseline
from methods.danmf import scaled

USES_WEIGHTS = True
USES_TRUE_K = True


# như danmf, chỉ thay K ước lượng bằng K thật; tầng đầu giữ công thức max(2K, K + 16)
def run(g, k):
    h, mean_w = scaled(g)
    info = {"weight_divisor": mean_w, "k_source": "truth", "k": k}
    return run_baseline("DANMF", h, {"layers": [max(2 * k, k + 16), k]}, info), info
