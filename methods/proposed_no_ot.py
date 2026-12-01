from __future__ import annotations

import dotccm

USES_WEIGHTS = True


# bỏ vận tải tối ưu: D = 1 - khối lượng chung, beta = 0, không dựng chi phí nền; chọn tập và Pha II như v3
def config():
    return dict(dotccm.load_config(), variant="no_ot", beta=0.0)


def run(g):
    out = dotccm.run(g, dotccm.load_config(), transport=False)
    return out["cover"], {"status": out["status"], "added_memberships": out["added_memberships"],
                          "step_seconds": out["timing"]}
