# Undervisited Radar v2 — Median-7 Level Ranker

Entry for the make.fun bounty "Undervisited Radar: Rank the Next Roblox
Breakout". The program reads one snapshot of Roblox game records from
`/input/<id>.in` and writes a ranked shortlist of at most 10 game ids to
`/output/<id>.out` — the games under 25,000 total visits most likely to
pass 100,000 visits within the following 30 days.

## Approach

Each eligible game is projected 30 days out, then ranked by that
projection; only projections clearing a 50,000-visit gate are listed.

- **Level** — the median of the last 7 daily visit counts. v1 used a
  trimmed mean of the same window; v2 switches to the median, which a
  single spike day cannot move at all. On the public practice snapshots
  this measured strictly better: 12/13 cases at the pass bar vs 9/13,
  practice mean 0.661 vs 0.598, and no case worse than v1.
- **Growth** — the least-squares log slope over the nonzero tail of the
  daily series (so pre-release zeros do not drag the trend), blended
  75/25 with the slope over the last 4 tail days, then clipped to a sane
  band so a fading spike cannot fake momentum. The 30-day projection
  compounds this daily growth over the level.
- **Quality** — favorites share (favorites / visits, normalized) times
  a session-length factor: games people favorite and stay in longer are
  likelier to keep growing.

The whole-platform drift between the first and last day of the window
classifies the week — no-breakout, quiet, normal, or viral — and caps
the shortlist at 0 / 4 / 7 / 10 picks, so a dead week is answered with
an empty list and a quiet week with a short one instead of padding.

Stdlib only, deterministic, O(n log n). Run: `python3 main.py` with the
snapshot in `/input` (or set `MAKEFUN_INPUT_DIR` / `MAKEFUN_OUTPUT_DIR`).
