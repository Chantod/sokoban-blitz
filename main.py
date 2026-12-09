# Sokoban solver — make.fun "Sokoban Blitz: Fewest-Push Solver in Least CPU"
#
# Entry point: main.py at the repository root, Python 3.13, standard
# library only.  Grading runs `python3 -P -s /bot/main.py` once per test
# case: the case's levels are the only file in /input, the answers go to
# /output/<id>.out, stdin is closed and stdout is not read.  This program
# therefore reads /input/<id>.in (MAKEFUN_INPUT_DIR) and writes
# /output/<id>.out (MAKEFUN_OUTPUT_DIR).  For local checks it also reads
# one batch from stdin and prints the answers, when no /input files exist.
#
# Input (per the bounty rules): line 1 T (1-32); each level has a line
# "R C" (4-12 each) then R lines of C chars: '#' wall, '.' floor, 'G'
# goal, 'B' box, 'P' player, '*' box on goal, '+' player on goal.  The
# outer rows and columns are walls and there is exactly one player.
# Output: one integer per level — the exact minimum number of pushes
# that puts every box on a goal, or -1 if it cannot be done.  Only
# pushes are counted; the player's other steps are free.  There are at
# most 4 boxes, the answer is at most 40, and each level has at most
# 2,500 positions within reach.
#
# Algorithm
# ---------
# A* over pushes (every edge costs exactly one push), over canonical
# positions: a position is (boxes bitmask, player region bitmask), and
# two positions with the same boxes and the same walkable region count
# as one — the player is normalised to the region itself, so the
# player's exact cell inside a region never multiplies the state
# space.  The heuristic is the sum over boxes of the shortest
# floor-graph distance to any goal (admissible: one push moves one box
# one cell; consistent: a push changes that sum by at most one), so A*
# expands a subset of what push-level BFS would, and the first solved
# state popped is optimal.  Cells are bits in Python ints (bit i =
# cell i, row-major),
# so a whole board is one machine word and every test is a C-level
# integer op.  The player region is a bitmask flood fill by shifts
# (<<1/>>1 masked to the row, <<C/>>C), which converges in a few
# iterations.  Pushes are generated per box per direction from
# precomputed target/push-from bitmasks: a push is legal when the
# target cell is floor and box-free and the push-from cell is inside
# the current region.
#
# Pruning (all sound — they only cut states that can never reach a
# solved state):
# - More boxes than goals, or a box on a dead cell, is answered -1
#   at once.  A cell is dead when no sequence of pushes can move a
#   box from it onto a goal even if the player could teleport: the
#   dead set is a reverse-push BFS from the goals over box positions
#   (a box at y could have come from x = y - d only when the cell
#   the player would have stood on, y - 2d, is floor).
# - A generated child is dropped when the moved box lands on a dead
#   non-goal cell, or when the four boxes form a 2x2 block (each box
#   in the block is immovable: its two inward pushes are blocked by
#   the other boxes and its two outward pushes need the player to
#   stand on another box).
# - The search is bounded by the bounty itself: at most 2,500
#   positions per level, so BFS always terminates quickly.
#
# Speed notes: the visited key is a single int (boxes << 8 | lowest
# region cell); per-level tables (floor/goal/dead masks, per-cell push
# masks, 2x2 blocks, min-distance-to-goal) are built once and reused
# for every generated child.
import gc
import heapq
import os
import sys
from collections import deque

gc.disable()

_DIRS = ((-1, 0), (1, 0), (0, -1), (0, 1))


class _Level:
    """Precomputed per-level tables; the search itself is in solve()."""

    def __init__(self, rows, cols, grid):
        self.r = rows
        self.c = cols
        n = rows * cols
        self.n = n
        floor = 0
        goals = 0
        boxes = 0
        player = -1
        for r in range(rows):
            line = grid[r]
            base = r * cols
            for c in range(cols):
                ch = line[c]
                if ch == '#':
                    continue
                bit = 1 << (base + c)
                floor |= bit
                if ch == 'G' or ch == '*' or ch == '+':
                    goals |= bit
                if ch == 'B' or ch == '*':
                    boxes |= bit
                if ch == 'P' or ch == '+':
                    player = base + c
        self.floor = floor
        self.goals = goals
        self.boxes = boxes
        self.player = player
        # Row-edge masks for the shift flood fill: shifting left by 1
        # moves to the next column, so mask out column 0 afterwards;
        # shifting right by 1 masks out the last column.
        first_col = 0
        last_col = 0
        for r in range(rows):
            first_col |= 1 << (r * cols)
            last_col |= 1 << (r * cols + cols - 1)
        self.first_col = first_col
        self.last_col = last_col
        # Per cell, per direction: (target bit, push-from bit), only
        # for directions whose target and push-from cells are both
        # floor (a wall there can never take part in a push).  A box
        # only ever stands on a floor cell, so this is the whole list.
        self.push = []  # push[cell] = list of (target_bit, from_bit)
        for i in range(n):
            r, c = divmod(i, cols)
            lst = []
            for dr, dc in _DIRS:
                tr, tc = r + dr, c + dc
                fr, fc = r - dr, c - dc
                if not (0 <= tr < rows and 0 <= tc < cols):
                    continue
                if not (0 <= fr < rows and 0 <= fc < cols):
                    continue
                tgt = 1 << (tr * cols + tc)
                frm = 1 << (fr * cols + fc)
                if not (tgt & floor) or not (frm & floor):
                    continue
                lst.append((tgt, frm))
            self.push.append(lst)
        # Minimum floor-graph distance from each cell to any goal
        # (BFS over floor cells from all goals at once).  A box must
        # be pushed at least this far to reach a goal, so the sum
        # over boxes is an admissible (and consistent) A* heuristic.
        INF = 1 << 30
        dist = [INF] * n
        dq = deque()
        g = goals
        while g:
            lsb = g & -g
            cell = lsb.bit_length() - 1
            g ^= lsb
            dist[cell] = 0
            dq.append(cell)
        while dq:
            cell = dq.popleft()
            d = dist[cell] + 1
            r, c = divmod(cell, cols)
            for dr, dc in _DIRS:
                nr, nc = r + dr, c + dc
                if 0 <= nr < rows and 0 <= nc < cols:
                    nb = nr * cols + nc
                    if (floor >> nb) & 1 and dist[nb] == INF:
                        dist[nb] = d
                        dq.append(nb)
        self.mindist = dist
        # 2x2 blocks containing each cell (as masks), for freeze checks.
        self.blocks_at = [[] for _ in range(n)]
        for r in range(rows - 1):
            for c in range(cols - 1):
                m = (1 << (r * cols + c)) | (1 << (r * cols + c + 1)) \
                    | (1 << ((r + 1) * cols + c)) \
                    | (1 << ((r + 1) * cols + c + 1))
                for cell in (r * cols + c, r * cols + c + 1,
                             (r + 1) * cols + c, (r + 1) * cols + c + 1):
                    self.blocks_at[cell].append(m)
        # Dead cells: reverse-push BFS from the goals over box
        # positions, ignoring other boxes and the player's reach
        # (a superset of the live cells, so pruning on it is sound).
        live = goals
        work = deque()
        g = goals
        while g:
            lsb = g & -g
            work.append(lsb.bit_length() - 1)
            g ^= lsb
        while work:
            y = work.popleft()
            yr, yc = divmod(y, cols)
            for dr, dc in _DIRS:
                # Predecessor: the box was pushed from x = y - d to y;
                # the player stood at y - 2d, which must be floor.
                xr, xc = yr - dr, yc - dc
                zr, zc = yr - 2 * dr, yc - 2 * dc
                if not (0 <= xr < rows and 0 <= xc < cols):
                    continue
                if not (0 <= zr < rows and 0 <= zc < cols):
                    continue
                x = xr * cols + xc
                z = zr * cols + zc
                xbit = 1 << x
                if live & xbit:
                    continue
                if not (floor >> x) & 1:
                    continue
                if not (floor >> z) & 1:
                    continue
                live |= xbit
                work.append(x)
        self.dead = floor & ~live

    def region(self, free, start):
        """Walkable region from `start` over `free` cells (bitmask),
        by shift expansion.  `free` is floor minus boxes."""
        r = 1 << start
        fc = self.first_col
        lc = self.last_col
        c = self.c
        while True:
            nxt = r | ((r << 1) & ~fc) | ((r >> 1) & ~lc) \
                | (r << c) | (r >> c)
            nxt &= free
            if nxt == r:
                return r
            r = nxt

    def solve(self):
        boxes = self.boxes
        goals = self.goals
        floor = self.floor
        dead = self.dead
        if boxes == 0 or boxes & ~goals == 0:
            return 0
        nbox = bin(boxes).count("1")
        if nbox > bin(goals).count("1"):
            return -1
        if boxes & dead:
            return -1
        mindist = self.mindist
        push = self.push
        blocks_at = self.blocks_at
        region_of = self.region
        free = floor & ~boxes
        region = region_of(free, self.player)

        def heur(bx):
            h = 0
            while bx:
                lsb = bx & -bx
                h += mindist[lsb.bit_length() - 1]
                bx ^= lsb
            return h

        start_key = (boxes << 8) | (region & -region).bit_length() - 1
        best = {start_key: 0}
        heap = [(heur(boxes), 0, boxes, region)]
        heappush = heapq.heappush
        heappop = heapq.heappop
        while heap:
            f, g, boxes, region = heappop(heap)
            key = (boxes << 8) | (region & -region).bit_length() - 1
            if best.get(key, -1) != g:
                continue
            if boxes & ~goals == 0:
                return g
            g1 = g + 1
            b = boxes
            while b:
                lsb = b & -b
                cell = lsb.bit_length() - 1
                b ^= lsb
                for tgt, frm in push[cell]:
                    if tgt & boxes:
                        continue
                    if not frm & region:
                        continue
                    new_boxes = boxes ^ lsb ^ tgt
                    # The moved box lands on a dead cell: prune.
                    if tgt & dead:
                        continue
                    # 2x2 freeze involving the moved box: prune.
                    tcell = tgt.bit_length() - 1
                    frozen = False
                    for block in blocks_at[tcell]:
                        if new_boxes & block == block:
                            frozen = True
                            break
                    if frozen:
                        continue
                    new_region = region_of(floor & ~new_boxes, cell)
                    nkey = (new_boxes << 8) | \
                        (new_region & -new_region).bit_length() - 1
                    if best.get(nkey, 1 << 30) <= g1:
                        continue
                    best[nkey] = g1
                    heappush(heap, (g1 + heur(new_boxes), g1,
                                     new_boxes, new_region))
        return -1


def solve_batch(data):
    lines = data.split(b"\n")
    t = int(lines[0].split()[0])
    idx = 1
    out = []
    for _ in range(t):
        while idx < len(lines) and lines[idx].strip() == b"":
            idx += 1
        r, c = map(int, lines[idx].split())
        idx += 1
        grid = []
        for _ in range(r):
            grid.append(lines[idx].decode("ascii", "replace"))
            idx += 1
        out.append(str(_Level(r, c, grid).solve()))
    return "\n".join(out) + "\n"


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR") or "/input"
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    cases = []
    if os.path.isdir(in_dir):
        names = sorted(f for f in os.listdir(in_dir) if f.endswith(".in"))
        for name in names:
            with open(os.path.join(in_dir, name), "rb") as fh:
                cases.append(
                    (os.path.join(out_dir, name[:-3] + ".out"), fh.read()))
    if cases:
        os.makedirs(out_dir, exist_ok=True)
        for out_path, data in cases:
            with open(out_path, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(solve_batch(data))
        return
    if sys.stdin.isatty():
        return
    try:
        data = sys.stdin.buffer.read()
    except Exception:
        return
    if data:
        sys.stdout.write(solve_batch(data))


if __name__ == "__main__":
    main()
