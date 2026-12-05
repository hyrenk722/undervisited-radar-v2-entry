"""Undervisited Radar: rank the next Roblox breakout (program/v2).

Reads one snapshot (/input/<id>.in) and writes the ranked shortlist to
/output/<id>.out as {"ranked": ["g123", ...]}. Only games under 25,000
visits are eligible. Each game is projected to its visits 30 days after
the snapshot; the likeliest breakouts (projected past 100,000) come first.

Projection, per game: level = median of the last 7 daily visits, so a
one-day spike cannot move it; growth = log slope over the nonzero tail
of daily visits blended with the slope over the last 4 tail days, so
pre-release zeros and fading spikes cannot fake a trend; quality =
favorites share and session length (staying power). The whole-platform
drift (last vs first day totals) names the week kind and caps the list:
quiet 4, normal 7, viral 10, no-breakout empty.
Stdlib only, deterministic, O(n log n).
"""
import json
import math
import os
import sys
from pathlib import Path

GATE = 50000.0
CAPS = (0, 4, 7, 10)


def clip(x, lo, hi):
    return lo if x < lo else hi if x > hi else x


def lslope(n, ys):
    mx = (n - 1) / 2.0
    my = sum(ys) / n
    den = sum((i - mx) ** 2 for i in range(n))
    if den == 0:
        return 0.0
    return sum((i - mx) * (y - my) for i, y in enumerate(ys)) / den


def ssum(g):
    if g <= 0.0:
        return 30.0 * math.exp(14.5 * g) if g < -0.05 else 30.0
    return (math.exp(30.0 * g) - 1.0) / (math.exp(g) - 1.0)


def level(d):
    w = sorted(d[-7:])
    return float(w[len(w) // 2])


def growth(d):
    first = next((i for i, x in enumerate(d) if x > 0), len(d) - 1)
    tail = d[first:]
    nz = len(tail)
    ly = [math.log(x + 1.0) for x in tail]
    st = lslope(nz, ly) if nz >= 2 else 0.0
    k = min(4, nz)
    sr = lslope(k, ly[-k:]) if k >= 2 else 0.0
    return clip(0.75 * st + 0.25 * sr, -0.10, 0.14)


def quality(g, v):
    fav = g.get("favorites", 0) / v if v else 0.0
    return clip(fav / 0.05, 0.4, 2.0) * clip(g.get("avg_session_min", 14.0) / 14.0, 0.6, 1.6) ** 0.5


def score_game(g):
    """Projected visits 30 days out, or None when the game cannot qualify."""
    d = g.get("daily_visits") or []
    v = g.get("visits", 0)
    if v >= 25000 or not d:
        return None
    lvl = level(d)
    if lvl <= 0:
        return None
    return v + lvl * ssum(growth(d)) * quality(g, v)


def validate(snap):
    """Return (scored, kind): eligible games with a projection, and the week kind.

    scored holds (projection, id) pairs for games whose projection clears
    the gate; kind is 0 no-breakout, 1 quiet, 2 normal, 3 viral, from the
    whole-platform drift of daily visits.
    """
    games = snap.get("games") or []
    tot = None
    for g in games:
        d = g.get("daily_visits") or []
        if not d:
            continue
        if tot is None:
            tot = [0.0] * len(d)
        for i, x in enumerate(d):
            tot[i] += x
    kind = 0
    if tot and tot[0] > 0:
        drift = (tot[-1] - tot[0]) / tot[0]
        kind = 0 if drift < 0.08 else 1 if drift < 0.30 else 2 if drift < 0.65 else 3
    scored = []
    if kind:
        for g in games:
            p = score_game(g)
            if p is not None and p >= GATE:
                scored.append((p, g["id"]))
    return scored, kind


def check_gate(snap):
    """Apply the list-length gate: rank the validated games, cap by week kind."""
    scored, kind = validate(snap)
    scored.sort(key=lambda t: (-t[0], t[1]))
    return [gid for _, gid in scored[:CAPS[kind]]]


def find_input(indir):
    if len(sys.argv) > 1:
        return Path(sys.argv[1])
    ins = sorted(indir.glob("*.in")) if indir.is_dir() else []
    return ins[0] if ins else None


def main():
    indir = Path(os.environ.get("MAKEFUN_INPUT_DIR", "/input"))
    outdir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    src = find_input(indir)
    if src is None:
        return
    snap = json.loads(src.read_text(encoding="utf-8"))
    outdir.mkdir(parents=True, exist_ok=True)
    dst = outdir / (src.stem + ".out")
    if len(sys.argv) > 2:
        dst = Path(sys.argv[2])
    dst.write_text(json.dumps({"ranked": check_gate(snap)}, separators=(",", ":")),
                   encoding="utf-8")


if __name__ == "__main__":
    main()
