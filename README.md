# Undervisited Radar

A small, dependency-free Python program that scans a snapshot of
little-known Roblox games and predicts which of them are about to break
out. It reads one JSON snapshot and writes a ranked shortlist of game
ids — the games still under 25,000 lifetime visits that look most
likely to surge past 100,000 visits within the next thirty days.

## Running it

```bash
python3 main.py [input_file [output_file]]
```

With no arguments, the program takes the first `*.in` file found in
`$MAKEFUN_INPUT_DIR` (default `/input`) and writes its answer into
`$MAKEFUN_OUTPUT_DIR` (default `/output`) under the same file stem with
an `.out` extension. The answer is compact JSON of the form
`{"ranked":["g123", ...]}` with at most ten entries.

## How the ranking works

Every game is scored by projecting its traffic thirty days forward:

1. **Level** — the median daily visit count over the last seven days.
   A median is used instead of an average so that a single viral spike
   day cannot inflate a game's baseline.
2. **Growth** — the series is trimmed to its nonzero tail (dropping
   pre-release zeros), converted to log scale, and fitted with a
   least-squares slope. The whole-tail slope is blended 75/25 with the
   slope of the final four days, then clamped to a sane band. The
   projected new visits accumulate this growth geometrically over the
   thirty-day horizon, with a softened decay curve for shrinking games.
3. **Quality** — the projection is scaled by an appeal factor built
   from the game's favourite share and its average session length, so
   games that players love and linger in rank above hollow traffic.

On top of the per-game scores, the snapshot week itself is classified
by the platform-wide drift in total daily visits: flat, quiet, normal,
or viral. A flat week produces an empty answer, and the busier the
week, the longer the list (4, 7, or 10 picks). Only games whose
projection clears 50,000 visits are listed, ordered by projection with
ties broken by game id.

## Properties

- Python 3, standard library only.
- Fully deterministic: the same snapshot always yields the same list.
- Runs in well under a second on snapshot-sized inputs.
