# SPDX-License-Identifier: MIT
"""Fastest maze shortest-path solver (pure stdlib, Python 3.13).

Reads every maze from the single .in file under MAKEFUN_INPUT_DIR
(fallback /input) and writes one answer line per maze to the matching
.out file under MAKEFUN_OUTPUT_DIR (fallback /output).

Strategy, chosen per maze:
  * no walls at all        -> the Manhattan distance, in O(1);
  * few walls, short span  -> bit-parallel BFS: the whole frontier is
    one Python int, widened a level at a time with shifts and masks;
  * middle wall density    -> bidirectional BFS, a level at a time
    from S and from E over a byte grid padded with a wall border, so
    neighbour steps need no bounds checks and never wrap a row;
  * dense / corridor mazes -> plain level-by-level BFS from S over
    the same padded grid, touching only cells S can reach.
"""
import os

# Byte translation tables, built once at import.
# _BITS: open cells become ASCII '1', walls and newlines '0', so the
# translated maze read backwards is a binary literal for int(..., 2).
_BITS = bytes(49 if i in (46, 83, 69) else 48 for i in range(256))
# _GRID: wall -> 0, open -> 3; the two searches mark visited cells
# 1 (from S) and 2 (from E), so one byte compare tells them apart.
_GRID = bytes(3 if i in (46, 83, 69) else 0 for i in range(256))


def _bitset(chunk, width, start, goal):
    """Bit-parallel BFS. `chunk` is the maze rows joined by '\\n';
    with a trailing newline every row has stride `width` (= cols+1,
    the newline column acting as a wall), and cell i is bit i."""
    data = chunk + b"\n"
    open_mask = int(data.translate(_BITS)[::-1], 2)
    frontier = 1 << start
    avail = open_mask ^ frontier
    target = 1 << goal
    dist = 0
    while frontier:
        if frontier & target:
            return dist
        frontier = (
            (frontier << 1)
            | (frontier >> 1)
            | (frontier << width)
            | (frontier >> width)
        ) & avail
        avail ^= frontier
        dist += 1
    return -1


def _bidirectional(rows, cols):
    """Bidirectional BFS over a wall-padded byte grid.

    The padding means p-1, p+1, p-width and p+width are always inside
    the grid and a step off any edge lands on a wall byte, so the
    inner loop is four bare byte compares per cell. Levels alternate
    strictly between the two sides, which keeps the two frontier
    distances within one of each other; the first step from one
    side's frontier onto a cell the other side has marked therefore
    closes a shortest path, of length dist_a + dist_b after the step.
    """
    width = cols + 2
    border = b"#" * width
    grid = bytearray(
        b"".join([border] + [b"#" + row + b"#" for row in rows] + [border])
    )
    start = grid.index(83)
    goal = grid.index(69)
    grid = grid.translate(_GRID)
    grid[start] = 1
    grid[goal] = 2
    front_a = [start]
    front_b = [goal]
    dist_a = 0
    dist_b = 0
    while front_a and front_b:
        # Expand the S side by one level.
        dist_a += 1
        nxt = []
        append = nxt.append
        for p in front_a:
            q = p - 1
            v = grid[q]
            if v == 3:
                grid[q] = 1
                append(q)
            elif v == 2:
                return dist_a + dist_b
            q = p + 1
            v = grid[q]
            if v == 3:
                grid[q] = 1
                append(q)
            elif v == 2:
                return dist_a + dist_b
            q = p - width
            v = grid[q]
            if v == 3:
                grid[q] = 1
                append(q)
            elif v == 2:
                return dist_a + dist_b
            q = p + width
            v = grid[q]
            if v == 3:
                grid[q] = 1
                append(q)
            elif v == 2:
                return dist_a + dist_b
        front_a = nxt
        if not front_a:
            break
        # Expand the E side by one level.
        dist_b += 1
        nxt = []
        append = nxt.append
        for p in front_b:
            q = p - 1
            v = grid[q]
            if v == 3:
                grid[q] = 2
                append(q)
            elif v == 1:
                return dist_a + dist_b
            q = p + 1
            v = grid[q]
            if v == 3:
                grid[q] = 2
                append(q)
            elif v == 1:
                return dist_a + dist_b
            q = p - width
            v = grid[q]
            if v == 3:
                grid[q] = 2
                append(q)
            elif v == 1:
                return dist_a + dist_b
            q = p + width
            v = grid[q]
            if v == 3:
                grid[q] = 2
                append(q)
            elif v == 1:
                return dist_a + dist_b
        front_b = nxt
    return -1


def _unidirectional(rows, cols):
    """Plain level-by-level BFS from S over the padded byte grid.

    Cheapest when the maze is dense or corridor-like: it touches
    only the cells S can actually reach (one side of a wall line,
    the corridor network of a perfect maze), where a search from
    both ends would pay to explore E's side as well.
    """
    width = cols + 2
    border = b"#" * width
    grid = bytearray(
        b"".join([border] + [b"#" + row + b"#" for row in rows] + [border])
    )
    start = grid.index(83)
    goal = grid.index(69)
    grid = grid.translate(_GRID)
    grid[start] = 1
    frontier = [start]
    dist = 0
    while frontier:
        dist += 1
        nxt = []
        append = nxt.append
        for p in frontier:
            q = p - 1
            if grid[q] == 3:
                if q == goal:
                    return dist
                grid[q] = 1
                append(q)
            q = p + 1
            if grid[q] == 3:
                if q == goal:
                    return dist
                grid[q] = 1
                append(q)
            q = p - width
            if grid[q] == 3:
                if q == goal:
                    return dist
                grid[q] = 1
                append(q)
            q = p + width
            if grid[q] == 3:
                if q == goal:
                    return dist
                grid[q] = 1
                append(q)
        frontier = nxt
    return -1


def _solve(chunk):
    """Answer for one maze: rows joined by b'\\n', no trailing newline."""
    nl = chunk.find(b"\n")
    cols = len(chunk) if nl < 0 else nl
    width = cols + 1  # stride including the newline column
    start = chunk.index(83)
    goal = chunk.index(69)
    sr, sc = divmod(start, width)
    gr, gc = divmod(goal, width)
    manhattan = abs(sr - gr) + abs(sc - gc)
    if manhattan == 1:
        return 1
    walls = chunk.count(35)
    if walls == 0:
        return manhattan
    cells = len(chunk) - chunk.count(10)
    # Bit-parallel BFS costs roughly one big-int sweep of `cells`
    # bits per level, and the level count tracks the path length.
    # It wins while walls are sparse (path near the Manhattan span)
    # and the span-times-size product stays modest. In the middle
    # band, where branching is constrained but paths still twist
    # (near-percolation random walls, looped mazes), searching from
    # both ends reaches far fewer cells than either alone. Dense
    # and corridor mazes (perfect, serpentine, wall lines) go to
    # the plain search, whose cost tracks cells S can reach.
    if walls * 25 <= cells * 9 and manhattan * cells <= 500_000_000:
        return _bitset(chunk, width, start, goal)
    if walls * 20 <= cells * 9 and manhattan * cells <= 500_000_000:
        return _bidirectional(chunk.split(b"\n"), cols)
    return _unidirectional(chunk.split(b"\n"), cols)


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR") or "/input"
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    for name in sorted(os.listdir(in_dir)):
        if not name.endswith(".in"):
            continue
        with open(os.path.join(in_dir, name), "rb") as fh:
            data = fh.read()
        answers = []
        for chunk in data.split(b"\n\n"):
            chunk = chunk.strip(b"\n")
            if chunk:
                answers.append(str(_solve(chunk)))
        out_name = name[:-3] + ".out"
        with open(os.path.join(out_dir, out_name), "w") as fh:
            fh.write("\n".join(answers))
            if answers:
                fh.write("\n")


if __name__ == "__main__":
    main()
