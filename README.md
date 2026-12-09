# Sokoban Blitz: Fewest-Push Solver in Least CPU — solver

Entry for the make.fun bounty "Sokoban Blitz: Fewest-Push Solver
in Least CPU" (slug
`u-bryanphan-sokoban-blitz-fewest-push-solver-in-least-10104419`).

## Files

- `main.py` — the entry. Python 3.13, standard library only.
- `LICENSE` — MIT.
- `tests/` — verification and benchmarks (not part of the entry).

## Algorithm

A* over pushes (every edge costs one push) on canonical
positions: a position is (boxes bitmask, player region bitmask),
so the player's exact cell inside a walkable region never
multiplies the state space. The heuristic is the sum over boxes
of the shortest floor-graph distance to any goal (admissible and
consistent), so A* expands a subset of what push-level BFS would
and the first solved state popped is optimal. Cells are bits in
Python ints; the player region is a bitmask flood fill by shifts.
Pruning (all sound): more boxes than goals → −1; a box on a dead
cell (reverse-push reachability from the goals, player treated as
able to teleport) → prune; four boxes in a 2×2 block are frozen
→ prune.

## Interface

Reads `/input/<id>.in`, writes `/output/<id>.out`
(`MAKEFUN_INPUT_DIR` / `MAKEFUN_OUTPUT_DIR` override the paths).
Falls back to stdin/stdout for local sample checks only.
Output is one integer per level: the exact minimum pushes, or −1.

## Verified numbers (local VM, Python 3.12, median over runs)

- Kit `p1-practice` (6 levels): 24 ms per batch
- Kit `ex1-brief` / `ex2-edges`: 0.3–0.4 ms per batch

Cap is 0.82 s per test on a grader ~4–5× slower. Correctness:
the entry agrees with an independent single-step 0–1 BFS
brute-force reference on all kit examples and on 396 generated
levels (0 mismatches).

See `../REPORT.md` for the full report.
