"""Count canonical reachable positions of a level (plain push-BFS, no
dead-cell pruning, no heuristic) — the bounty's own notion of size.
Capped: returns >cap as soon as the count exceeds cap, so huge levels
are rejected fast."""
import importlib.util
spec = importlib.util.spec_from_file_location("m", "main.py")
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)


def count_positions(rows, cols, grid, cap=2500):
    lv = m._Level(rows, cols, grid)
    boxes = lv.boxes
    goals = lv.goals
    floor = lv.floor
    if boxes == 0 or boxes & ~goals == 0:
        return 1
    region = lv.region(floor & ~boxes, lv.player)
    start_key = (boxes << 8) | (region & -region).bit_length() - 1
    seen = {start_key}
    frontier = [(boxes, region)]
    push = lv.push
    while frontier:
        nxt = []
        for boxes, region in frontier:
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
                    nb = boxes ^ lsb ^ tgt
                    nr = lv.region(floor & ~nb, cell)
                    key = (nb << 8) | (nr & -nr).bit_length() - 1
                    if key in seen:
                        continue
                    seen.add(key)
                    if len(seen) > cap:
                        return len(seen)
                    nxt.append((nb, nr))
        frontier = nxt
    return len(seen)
