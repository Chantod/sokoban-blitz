"""Generate solvable Sokoban levels by reverse construction: start from
a solved state (boxes on goals) and apply random reverse pushes (pulls).
The resulting level is solvable in at most K pushes."""
import random
from gen_levels import border_walls, render


def reverse_level(rng, rows, cols, nboxes, style, pulls):
    walls = border_walls(rows, cols)
    if style == 'tight':
        for _ in range(rng.randint(2, 4)):
            walls.add((rng.randint(2, rows - 3), rng.randint(2, cols - 3)))
    elif style == 'rooms':
        for _ in range(rng.randint(1, 2)):
            if rng.random() < 0.5:
                r = rng.randint(2, rows - 3); gap = rng.randint(1, cols - 2)
                for c in range(1, cols - 1):
                    if c != gap: walls.add((r, c))
            else:
                c = rng.randint(2, cols - 3); gap = rng.randint(1, rows - 2)
                for r in range(1, rows - 1):
                    if r != gap: walls.add((r, c))
    free = [(r, c) for r in range(1, rows - 1) for c in range(1, cols - 1)
            if (r, c) not in walls]
    if len(free) < 2 * nboxes + 1:
        return None
    picks = rng.sample(free, 2 * nboxes + 1)
    goals = picks[:nboxes]
    boxes = list(picks[:nboxes])  # boxes start on goals
    player = picks[2 * nboxes]
    # region helper (flood fill over free cells)
    def region(start, boxset):
        seen = {start}
        dq = [start]
        while dq:
            r, c = dq.pop()
            for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                nb = (r + dr, c + dc)
                if nb in seen or nb in walls or nb in boxset:
                    continue
                seen.add(nb); dq.append(nb)
        return seen
    # Reverse of a forward push: forward, the player at B-d pushes the
    # box at B to B+d and ends at B.  In reverse, the box at B moves to
    # B-d and the player steps back to B-2d; the player first walks
    # (free) to B-d, so B-d must be in the player's region and B-2d
    # must be a free cell.
    last = None
    for _ in range(pulls):
        boxset = set(boxes)
        reg = region(player, boxset)
        moves = []
        for bi, (br, bc) in enumerate(boxes):
            for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                dest = (br - dr, bc - dc)      # box moves here
                back = (br - 2 * dr, bc - 2 * dc)  # player steps here
                if dest in walls or dest in boxset:
                    continue
                if back in walls or back in boxset:
                    continue
                if dest not in reg:
                    continue
                if last is not None and bi == last[0] and (dr, dc) == last[1]:
                    continue  # don't immediately undo the previous pull
                moves.append((bi, (dr, dc), dest, back))
        if not moves:
            break
        bi, (dr, dc), dest, back = rng.choice(moves)
        boxes[bi] = dest
        player = back
        last = (bi, (-dr, -dc))
    return render(rows, cols, walls, set(goals), boxes, player)
