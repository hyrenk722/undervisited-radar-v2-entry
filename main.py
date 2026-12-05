#!/usr/bin/env python3
"""Undervisited Radar — rank small Roblox games by breakout potential.

Reads one snapshot JSON describing games (total visits, favorites,
average session length and a per-day visit series) and writes a ranked
shortlist of the games most likely to break out over the next 30 days.

Only the standard library is used and the computation is deterministic:
the same snapshot always yields the same answer file.
"""

import json
import math
import os
import sys
from pathlib import Path

VISIT_CEILING = 25_000        # games at or above this are already "visited"
PROJECTION_GATE = 50_000.0    # a game must project past this to be listed
HORIZON_DAYS = 30             # projection horizon
RECENT_WINDOW = 7             # days used for the robust level estimate
LIST_CAPS = {1: 4, 2: 7, 3: 10}  # max picks per market-week kind


def clamp(value, low, high):
    return max(low, min(high, value))


def median_level(daily):
    """Median of the most recent RECENT_WINDOW days (upper median)."""
    window = daily[-RECENT_WINDOW:]
    ordered = sorted(window)
    return ordered[len(ordered) // 2]


def trend_slope(values):
    """Least-squares slope of values against 0..n-1; 0 when undefined."""
    n = len(values)
    if n < 2:
        return 0.0
    mean_x = (n - 1) / 2.0
    mean_y = sum(values) / n
    numerator = 0.0
    denominator = 0.0
    for i, y in enumerate(values):
        dx = i - mean_x
        numerator += dx * (y - mean_y)
        denominator += dx * dx
    if denominator == 0.0:
        return 0.0
    return numerator / denominator


def growth_rate(daily):
    """Blended log-growth of the active (nonzero) tail of the series."""
    start = 0
    while start < len(daily) and daily[start] <= 0:
        start += 1
    if start < len(daily):
        tail = daily[start:]
    else:
        tail = daily[-1:]
    logged = [math.log(x + 1.0) for x in tail]
    full_slope = trend_slope(logged)
    recent_slope = trend_slope(logged[-4:])
    blended = 0.75 * full_slope + 0.25 * recent_slope
    return clamp(blended, -0.10, 0.14)


def accrual_factor(g):
    """Sum of a geometric daily-growth series over the horizon."""
    if g <= 0.0:
        if g < -0.05:
            return HORIZON_DAYS * math.exp(14.5 * g)
        return float(HORIZON_DAYS)
    return (math.exp(HORIZON_DAYS * g) - 1.0) / (math.exp(g) - 1.0)


def engagement_factor(game):
    """Quality multiplier from favorite ratio and session length."""
    visits = game.get("visits", 0)
    favorites = game.get("favorites", 0)
    fav_ratio = favorites / visits if visits else 0.0
    fav_part = clamp(fav_ratio / 0.05, 0.4, 2.0)
    session = game.get("avg_session_min", 14.0)
    session_part = clamp(session / 14.0, 0.6, 1.6) ** 0.5
    return fav_part * session_part


def projected_visits(game):
    """Projected total visits 30 days out, or None if not a candidate."""
    visits = game.get("visits", 0)
    daily = game.get("daily_visits") or []
    if visits >= VISIT_CEILING or not daily:
        return None
    level = median_level(daily)
    if level <= 0:
        return None
    gained = level * accrual_factor(growth_rate(daily)) * engagement_factor(game)
    return visits + gained


def week_kind(games):
    """Classify the market week from the platform-wide daily drift."""
    totals = []
    for game in games:
        daily = game.get("daily_visits") or []
        for i, value in enumerate(daily):
            if i == len(totals):
                totals.append(0)
            totals[i] += value
    if not totals or totals[0] <= 0:
        return 0
    drift = (totals[-1] - totals[0]) / totals[0]
    if drift < 0.08:
        return 0
    if drift < 0.30:
        return 1
    if drift < 0.65:
        return 2
    return 3


def rank_games(snapshot):
    games = snapshot.get("games", [])
    kind = week_kind(games)
    if kind == 0:
        return []
    scored = []
    for game in games:
        projection = projected_visits(game)
        if projection is not None and projection >= PROJECTION_GATE:
            scored.append((game["id"], projection))
    scored.sort(key=lambda item: (-item[1], item[0]))
    cap = LIST_CAPS[kind]
    return [game_id for game_id, _ in scored[:cap]]


def resolve_input_path():
    if len(sys.argv) > 1:
        return Path(sys.argv[1])
    in_dir = Path(os.environ.get("MAKEFUN_INPUT_DIR", "/input"))
    candidates = sorted(in_dir.glob("*.in"))
    return candidates[0] if candidates else None


def resolve_output_path(source):
    if len(sys.argv) > 2:
        return Path(sys.argv[2])
    out_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    return out_dir / (source.stem + ".out")


def main():
    source = resolve_input_path()
    if source is None:
        return
    with source.open("r", encoding="utf-8") as handle:
        snapshot = json.load(handle)
    answer = {"ranked": rank_games(snapshot)}
    target = resolve_output_path(source)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("w", encoding="utf-8") as handle:
        handle.write(json.dumps(answer, separators=(",", ":")))


if __name__ == "__main__":
    main()
