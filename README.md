# Fastest Python 3.13 Maze Shortest-Path Solver

[![make.fun](https://make.fun/badge/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447.svg)](https://make.fun/bounty/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447)
[![rank](https://make.fun/badge/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447/yappp4/maze-shortest-path-20261218/rank.svg)](https://make.fun/bounty/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447)
[![reward](https://make.fun/badge/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447/yappp4/maze-shortest-path-20261218/reward.svg)](https://make.fun/bounty/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447)

Entry for the make.fun bounty
[Fastest Python 3.13 Maze Shortest-Path Solver](https://make.fun/bounty/u-anhtan7d123-fastest-python-3-13-maze-shortest-path-8cffe447):
for every maze in the input file, write the number of moves in a
shortest path from `S` to `E`, or `-1` when `E` cannot be reached.
Entries that pass every hidden test are ranked by least total CPU
time, so the program is built for speed first and clarity second.

## Input and output

The program is `main.py` at the repository root, run as
`python3 -P -s main.py` with the Python 3.13 standard library only.
It reads the single `.in` file under `MAKEFUN_INPUT_DIR` (falling
back to `/input`): one or more rectangular mazes of `#`, `.`, `S`
and `E`, separated by exactly one empty line, with no count line.
It writes the matching `.out` file under `MAKEFUN_OUTPUT_DIR`
(falling back to `/output`): one answer line per maze, in file
order. A move steps to the cell above, below, left or right, never
onto a `#` and never off the grid; mazes may have no wall border,
so edge cells can be open and moves never wrap around.

## How it works

Each maze is dispatched to the cheapest exact search for its shape:

- **No walls** — the answer is the Manhattan distance between `S`
  and `E`, returned in O(1) without any search. Adjacent `S`/`E`
  likewise answer 1 immediately.
- **Sparse walls** — bit-parallel breadth-first search. The maze is
  translated byte-wise to `0`/`1` ASCII and parsed backwards as a
  binary integer, so cell *i* is bit *i* (the newline column is a
  permanent wall bit, which stops row wrap). The frontier is one
  Python int; each level widens it with four shifts, three ORs and
  one AND against the still-unreached open cells, all in C. This
  wins while the path stays near the Manhattan span, because the
  cost is one big-int sweep per level rather than Python work per
  cell.
- **Middle wall density** — bidirectional breadth-first search
  over a byte grid padded with a wall border. The padding makes
  every neighbour step land inside the grid, so the inner loop is
  four bare byte compares per cell with no bounds checks. Levels
  alternate strictly between the `S` side and the `E` side (marked
  1 and 2 in the grid, walls 0, unreached open cells 3); the first
  step onto a cell the other side has marked closes a shortest
  path. Near-percolation random walls and looped mazes take this
  path: branching is constrained enough that two half-radius
  searches reach far fewer cells than one full-radius search.
- **Dense or corridor mazes** — plain level-by-level BFS from `S`
  over the same padded grid. Perfect mazes, serpentines and wall
  lines take this path: their long paths would make the
  bit-parallel sweep repeat over the whole grid thousands of
  times, and a search from both ends would pay to explore `E`'s
  side of a wall that `S` can never cross.

The dispatch uses only cheap C-level scans of the maze bytes
(`count`, `index`, `find`): wall share and Manhattan span times
cell count decide between the two searches, so no maze pays for a
search strategy that suits another shape.

## Verification

The solver was checked locally against a plain brute-force BFS on
thousands of small random mazes (varied sizes down to 1×N and N×1,
wall shares from 0% to 60%, with and without wall borders),
comparing exact shortest-path lengths including unreachable cases,
and timed on large synthetic mazes (open, random-wall, serpentine
and perfect mazes of roughly 300,000 cells) as well as the kit's
public examples through `grade-local`.

## License

MIT — see [LICENSE](LICENSE).
