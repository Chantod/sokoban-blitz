"""Generate hidden-like Sokoban levels for verification + benchmarking."""
import random


def render(rows, cols, walls, goals, boxes, player):
    g = [['.'] * cols for _ in range(rows)]
    for (r, c) in walls:
        g[r][c] = '#'
    for (r, c) in goals:
        g[r][c] = 'G'
    for (r, c) in boxes:
        g[r][c] = '*' if (r, c) in goals else 'B'
    pr, pc = player
    g[pr][pc] = '+' if (pr, pc) in goals else 'P'
    return [''.join(row) for row in g]


def border_walls(rows, cols):
    w = set()
    for r in range(rows):
        w.add((r, 0)); w.add((r, cols - 1))
    for c in range(cols):
        w.add((0, c)); w.add((rows - 1, c))
    return w


def random_level(rng, rows, cols, nboxes, ngoals, style):
    """Random walled level.  style: 'open' | 'rooms' | 'hall' | 'tight'."""
    walls = border_walls(rows, cols)
    if style == 'rooms':
        # interior wall segments with door gaps
        for _ in range(rng.randint(1, 3)):
            if rng.random() < 0.5:
                r = rng.randint(2, rows - 3)
                gap = rng.randint(1, cols - 2)
                for c in range(1, cols - 1):
                    if c != gap:
                        walls.add((r, c))
            else:
                c = rng.randint(2, cols - 3)
                gap = rng.randint(1, rows - 2)
                for r in range(1, rows - 1):
                    if r != gap:
                        walls.add((r, c))
    elif style == 'hall':
        # winding corridor: carve a random walk corridor, wall the rest
        cells = set((r, c) for r in range(1, rows - 1) for c in range(1, cols - 1))
        path = [(1, 1)]
        r, c = 1, 1
        while len(path) < (rows - 2) * (cols - 2) // 2:
            dr, dc = rng.choice([(0, 1), (1, 0), (0, -1), (-1, 0)])
            nr, nc = r + dr, c + dc
            if 1 <= nr < rows - 1 and 1 <= nc < cols - 1 and (nr, nc) not in path:
                path.append((nr, nc))
                r, c = nr, nc
            if rng.random() < 0.1:
                break
        for cell in cells:
            if cell not in path:
                walls.add(cell)
    elif style == 'tight':
        # small room with interior pillars
        for _ in range(rng.randint(2, 4)):
            r = rng.randint(2, rows - 3); c = rng.randint(2, cols - 3)
            walls.add((r, c))
    free = [(r, c) for r in range(1, rows - 1) for c in range(1, cols - 1)
            if (r, c) not in walls]
    if len(free) < nboxes + ngoals + 1:
        return None
    picks = rng.sample(free, nboxes + ngoals + 1)
    boxes = picks[:nboxes]
    goals = picks[nboxes:nboxes + ngoals]
    player = picks[-1]
    return render(rows, cols, walls, set(goals), boxes, player)


def batch_text(levels):
    out = [str(len(levels))]
    for (r, c, grid) in levels:
        out.append(f"{r} {c}")
        out.extend(grid)
    return ("\n".join(out) + "\n").encode()
