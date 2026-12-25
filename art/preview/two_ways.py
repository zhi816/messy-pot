"""Walks over a level's map: are there two that share no cell? Used by the picture sheets of the shops (shop_sheets.py, shop_sheets_late.py)."""
from collections import deque

FOOT = '.,'                                                                 # what a cook or guest can walk on


def beside(rows, cells):
    """the floor cells next to some cells"""
    H, W = len(rows), len(rows[0])
    return {(c + i, r + j) for c, r in cells for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)) if 0 <= r + j < H and 0 <= c + i < W and rows[r + j][c + i] in FOOT}


def tables(rows):
    """the tables of a map: cells that touch are one table"""
    out = []
    for t in ((c, r) for r, row in enumerate(rows) for c, ch in enumerate(row) if ch == 't'):
        for q in out:
            if any(abs(t[0] - x) + abs(t[1] - y) == 1 for x, y in q): q.append(t); break
        else: out.append([t])
    return out


def ways(rows, a, b, walls=()):
    """up to two walks from any cell of a to any cell of b that share no cell (Suurballe on a small grid: find one, turn it round, find another)"""
    H, W = len(rows), len(rows[0]); free = lambda c: 0 <= c[1] < H and 0 <= c[0] < W and (rows[c[1]][c[0]] in FOOT) and c not in walls
    near = lambda c: [(c[0] + i, c[1] + j) for i, j in ((1, 0), (0, 1), (-1, 0), (0, -1)) if free((c[0] + i, c[1] + j))]
    used = {}                                                               # used[u] = v : the walk goes from u to v
    ends = []
    for _ in range(2):
        q, seen = deque(), {}
        for s in a:
            if s not in used and s not in ends and (s, 1) not in seen: seen[(s, 1)] = None; q.append((s, 1))                    # (cell, 1) = on it and free to leave; (cell, 0) = arrived on a cell the other walk uses: only back along it
        back = {v: u for u, v in used.items()}; hit = None
        while q and hit is None:
            c, out = q.popleft()
            if out and c in b and c not in ends: hit = (c, out); break
            nxt = [(back[c], 1)] if not out and c in back else []
            if out:
                for n in near(c):
                    if used.get(c) == n: continue
                    nxt.append((n, 0 if n in used or n in ends else 1))
                if c in used and c in back: nxt.append((back[c], 1))
            for n in nxt:
                if n not in seen: seen[n] = (c, out); q.append(n)
        if hit is None: break
        p = [hit]
        while seen[p[-1]] is not None: p.append(seen[p[-1]])
        p = [c for c, _ in p[::-1]]
        for u, v in zip(p, p[1:]):
            if used.get(v) == u: del used[v]
        for u, v in zip(p, p[1:]):
            if back.get(u) != v: used[u] = v
        ends.append(hit[0])
    out, starts = [], [u for u in used if u not in used.values()] + [c for c in a if c in ends and c not in used]
    for s in starts:
        p = [s]
        while p[-1] in used: p.append(used[p[-1]])
        out.append(p)
    return out
