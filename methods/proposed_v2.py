from __future__ import annotations

import dotccm

USES_WEIGHTS = True


def config():
    return dotccm.load_config(dotccm.CONFIG_V2)


def run(g):
    out = dotccm.run(g, config())
    return out["cover"], {"status": out["status"], "added_memberships": out["added_memberships"],
                          "step_seconds": out["timing"]}
