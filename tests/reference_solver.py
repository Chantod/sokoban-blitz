"""Independent brute-force reference for verification only (NOT the entry).

Single-step BFS over (boxes frozenset, player cell): every player step
costs 0, every push costs 1 — implemented as a 0-1 BFS (deque) over
player moves, counting pushes.  Obviously correct, far too slow to
submit.  Returns the minimum pushes or -1.
"""
from collections import deque


def solve_level_bruteforce(rows, cols, grid):
    walls = set()
    goals = set()
    boxes = set()
    player = None
    for r in range(rows):
        for c in range(cols):
            ch = grid[r][c]
            if ch == '#':
                walls.add((r, c))
            if ch in 'G*+':
                goals.add((r, c))
            if ch in 'B*':
                boxes.add((r, c))
            if ch in 'P+':
                player = (r, c)
    if not boxes or all(b in goals for b in boxes):
        return 0
    if len(boxes) > len(goals):
        return -1
    start = (frozenset(boxes), player)
    # 0-1 BFS: dist[(boxes, player)] = min pushes
    dist = {start: 0}
    dq = deque([start])
    while dq:
        boxes_fs, (pr, pc) = dq.popleft()
        d = dist[(boxes_fs, (pr, pc))]
        for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            nr, nc = pr + dr, pc + dc
            if (nr, nc) in walls:
                continue
            if (nr, nc) in boxes_fs:
                br, bc = nr + dr, nc + dc
                if (br, bc) in walls or (br, bc) in boxes_fs:
                    continue
                nb = frozenset({b for b in boxes_fs if b != (nr, nc)} | {(br, bc)})
                if all(b in goals for b in nb):
                    return d + 1
                key = (nb, (nr, nc))
                if key not in dist:
                    dist[key] = d + 1
                    dq.append(key)
            else:
                key = (boxes_fs, (nr, nc))
                if key not in dist:
                    dist[key] = d
                    dq.appendleft(key)
    return -1


def solve_batch_bruteforce(data):
    lines = data.split(b"\n")
    t = int(lines[0].split()[0])
    idx = 1
    out = []
    for _ in range(t):
        while idx < len(lines) and lines[idx].strip() == b"":
            idx += 1
        r, c = map(int, lines[idx].split())
        idx += 1
        grid = [lines[idx + i].decode() for i in range(r)]
        idx += r
        out.append(str(solve_level_bruteforce(r, c, grid)))
    return "\n".join(out) + "\n"
