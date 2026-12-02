from __future__ import annotations

from datetime import datetime, timezone


def stamp(event: str, actor: str) -> dict[str, str]:
    return {"event": event, "actor": actor, "at": datetime.now(timezone.utc).isoformat()}


def proc(records, f):
    out = []
    for r in records:
        if f(r):
            out.append(r)
    return out
