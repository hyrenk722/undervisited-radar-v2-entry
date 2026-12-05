# Undervisited Radar v2

A ranker for the make.fun "Undervisited Radar" challenge: given a single
snapshot of Roblox games, pick the small games most likely to break out
over the following 30 days.

## Input / output

The program reads one snapshot JSON — either the file named by the first
command-line argument, or the first `*.in` file inside
`$MAKEFUN_INPUT_DIR` (default `/input`). It writes a compact JSON answer
`{"ranked": [...]}` into `$MAKEFUN_OUTPUT_DIR` (default `/output`),
reusing the input file's stem with an `.out` suffix (or the second
command-line argument, when given).

Each game record carries `id`, `visits`, `favorites`, an optional
`avg_session_min`, and a `daily_visits` series.

## Method

Only games still under 25,000 visits with a non-empty daily series are
considered. For every candidate the program projects its visit total
30 days ahead:

- **Level** — the median of the last 7 daily values. A median is used
  instead of a mean so that one viral spike day cannot inflate the
  baseline.
- **Growth** — the daily series is trimmed to its active tail (starting
  at the first nonzero day), log-transformed, and fitted with a
  least-squares slope. The full-tail slope is blended 75/25 with the
  slope of the last 4 days and clamped to [-0.10, 0.14], so both fading
  spikes and pre-release zeros are discounted.
- **Accrual** — the growth rate is turned into a 30-day multiplier via
  the closed-form sum of the geometric series, with a softened decay
  branch for shrinking games.
- **Engagement** — a quality factor combining the favorite-to-visit
  ratio and the average session length, each clamped to a sane band.

`projection = visits + level × accrual(growth) × engagement`.

Finally, the whole snapshot is classified into a market-week kind from
the platform-wide drift between the first and last day (quiet / normal
/ hot). Games projecting below 50,000 visits are dropped, the rest are
sorted by projection (ties by id), and the list is capped by week kind:
4 picks in a quiet week, 7 in a normal one, 10 in a hot one — and an
empty list when the market shows no breakout drift at all.

## Properties

- Python 3, standard library only.
- Fully deterministic: no randomness, no clock, no network.
- Runs in well under a second on the published example snapshots.
