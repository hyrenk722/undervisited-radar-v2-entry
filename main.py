#!/usr/bin/env python3
"""Undervisited Radar: pick small Roblox games most likely to break out.

The program consumes one JSON snapshot describing games that are still
below 25k lifetime visits, projects each game's visit count thirty days
into the future, and emits a short ranked list of the strongest breakout
candidates.  Which games appear (and how many) also depends on the
overall momentum of the platform during the snapshot week.

Usage:
    python3 main.py [input_file [output_file]]

Without arguments the first ``*.in`` file inside ``$MAKEFUN_INPUT_DIR``
(default ``/input``) is read and the answer is written as JSON into
``$MAKEFUN_OUTPUT_DIR`` (default ``/output``) under the same stem with an
``.out`` suffix.  Only the Python standard library is used and the result
is fully deterministic.
"""

import glob
import json
import math
import os
import sys

VISIT_CEILING = 25_000          # games at or above this are ineligible
PROJECTION_GATE = 50_000.0      # projected visits needed to be listed
HORIZON_DAYS = 30               # projection horizon, in days
LIST_CAPS = {1: 4, 2: 7, 3: 10}  # max picks per market-week category


def clamp(value, low, high):
    """Force ``value`` into the closed interval [low, high]."""
    return low if value < low else high if value > high else value


def regression_slope(points):
    """Least-squares slope of ``points`` regressed on indices 0..n-1."""
    n = len(points)
    if n < 2:
        return 0.0
    centre = (n - 1) / 2.0
    mean_y = sum(points) / n
    numerator = sum((i - centre) * (y - mean_y) for i, y in enumerate(points))
    denominator = sum((i - centre) ** 2 for i in range(n))
    return numerator / denominator if denominator else 0.0


def recent_level(daily):
    """Median daily traffic across the most recent week of ``daily``."""
    window = sorted(daily[-7:])
    return float(window[len(window) // 2])


def daily_growth(daily):
    """Blended log-growth rate of a daily-visit series.

    Leading zeros (pre-release days) are skipped so they cannot drag the
    trend down; the slope over the whole nonzero tail is mixed with the
    slope of its last four points to balance stability against recency.
    """
    start = next((i for i, v in enumerate(daily) if v > 0), len(daily) - 1)
    tail = daily[start:]
    logged = [math.log(v + 1.0) for v in tail]
    whole = regression_slope(logged)
    recent = regression_slope(logged[-4:])
    return clamp(0.75 * whole + 0.25 * recent, -0.10, 0.14)


def growth_multiplier(rate):
    """Sum of a 30-day geometric run at daily growth ``rate``."""
    if rate <= 0.0:
        if rate < -0.05:
            return HORIZON_DAYS * math.exp(14.5 * rate)
        return float(HORIZON_DAYS)
    return (math.exp(HORIZON_DAYS * rate) - 1.0) / (math.exp(rate) - 1.0)


def appeal_factor(game, visits):
    """Quality multiplier from favourite share and session length."""
    share = game.get("favorites", 0) / visits if visits else 0.0
    favourite_part = clamp(share / 0.05, 0.4, 2.0)
    session_part = clamp(game.get("avg_session_min", 14.0) / 14.0, 0.6, 1.6)
    return favourite_part * session_part ** 0.5


def projected_visits(game):
    """Projected visit count 30 days out, or None if the game is out."""
    daily = game.get("daily_visits") or []
    visits = game.get("visits", 0)
    if visits >= VISIT_CEILING or not daily:
        return None
    level = recent_level(daily)
    if level <= 0:
        return None
    gained = level * growth_multiplier(daily_growth(daily))
    return visits + gained * appeal_factor(game, visits)


def week_category(games):
    """Classify the snapshot week from platform-wide daily totals.

    Returns 0 (flat), 1 (quiet), 2 (normal) or 3 (viral) based on how
    much total daily traffic drifted between the first and last day.
    """
    totals = None
    for game in games:
        daily = game.get("daily_visits") or []
        if not daily:
            continue
        if totals is None:
            totals = [0.0] * len(daily)
        for day, count in enumerate(daily):
            if day < len(totals):
                totals[day] += count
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
    """Produce the final ordered list of breakout candidate ids."""
    games = snapshot.get("games") or []
    category = week_category(games)
    if category == 0:
        return []
    contenders = []
    for game in games:
        forecast = projected_visits(game)
        if forecast is not None and forecast >= PROJECTION_GATE:
            contenders.append((forecast, game["id"]))
    contenders.sort(key=lambda item: (-item[0], item[1]))
    return [game_id for _, game_id in contenders[:LIST_CAPS[category]]]


def locate_input():
    """Resolve the input path from argv or the input directory."""
    if len(sys.argv) > 1:
        return sys.argv[1]
    folder = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    candidates = sorted(glob.glob(os.path.join(folder, "*.in")))
    return candidates[0] if candidates else None


def destination_for(source):
    """Resolve the output path for a given input path."""
    if len(sys.argv) > 2:
        return sys.argv[2]
    folder = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    stem = os.path.splitext(os.path.basename(source))[0]
    return os.path.join(folder, stem + ".out")


def main():
    source = locate_input()
    if source is None:
        return
    with open(source, "r", encoding="utf-8") as handle:
        snapshot = json.load(handle)
    target = destination_for(source)
    os.makedirs(os.path.dirname(target) or ".", exist_ok=True)
    payload = json.dumps({"ranked": rank_games(snapshot)}, separators=(",", ":"))
    with open(target, "w", encoding="utf-8") as handle:
        handle.write(payload)


if __name__ == "__main__":
    main()
