"""Parse PBSU 'Script - Luzes.txt' into light entries with positions in raw 3ds coordinates."""
import re


def _num(s):
    s = (s or "").strip().rstrip("d")
    try:
        return float(s)
    except ValueError:
        return None


def parse(path):
    with open(path, encoding="utf-8", errors="replace") as f:
        lines = f.read().splitlines()
    entries, cur = [], None
    for ln in lines:
        ln = ln.strip()
        m = re.match(r"^\[([a-z_]+?)_?(\d*)\]$", ln)
        if m:
            cur = {"section": ln[1:-1], "kind": m.group(1)}
            entries.append(cur)
            continue
        if cur is not None and "=" in ln:
            k, v = ln.split("=", 1)
            cur[k.strip()] = v.strip()
    out = []
    for e in entries:
        ux, uy, uz = _num(e.get("posX")), _num(e.get("posY")), _num(e.get("posZ"))
        if ux is None or uy is None or uz is None:
            continue
        # Unity (x, y-up, z-forward) -> raw 3ds (x, y-forward, z-up)
        e["raw"] = (ux, uz, uy)
        sc = [_num(e.get(k)) for k in ("scaleX", "scaleY", "scaleZ")]
        sc = [s for s in sc if s]
        e["scale"] = max(sc) if sc else 0.2
        out.append(e)
    return out
