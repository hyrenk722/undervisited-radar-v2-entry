# Undervisited Radar v2 — Median-7 Level Ranker

Entry for the make.fun bounty "Undervisited Radar: Rank the Next Roblox
Breakout". The program reads one snapshot of Roblox game records from
`/input/<id>.in` and writes a ranked shortlist of at most 10 game ids to
`/output/<id>.out` — the games under 25,000 total visits most likely to
pass 100,000 visits within the following 30 days.

## Approach

Each eligible game is projected 30 days out:

- **Level** — the median of the last 7 daily visit counts. A median
  cannot be moved by a single spike day, unlike a mean (v1 used a
  trimmed mean; v2 switches to the median, which measured strictly
  better on the public practice snapshots: 12/13 cases at the pass bar
  vs 9/13, practice mean 0.661 vs 0.598, no case worse).
- **Growth** — the log slope over the nonzero tail of the daily series
  blended with the slope over its last 4 days, clipped to a sane band,
  so pre-release zeros and fading spikes cannot fake a trend.
- **Quality** — favorites share and average session length as staying
  power multipliers.

The whole-platform drift between the first and last day classifies the
week (no-breakout / quiet / normal / viral) and caps the list length at
0 / 4 / 7 / 10 picks, so a quiet week is answered with a short list and
a dead week with an empty one.

Stdlib only, deterministic, O(n log n). Run: `python3 main.py` with the
snapshot in `/input` (or set `MAKEFUN_INPUT_DIR` / `MAKEFUN_OUTPUT_DIR`).
