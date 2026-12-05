"""FBB: flow-based balanced bipartition (Yang and Wong, ICCAD 1994).

    python3 experiments/fbb.py FILE [TRIES]

Max-flow min-cut finds the cheapest cut between two cells but ignores side sizes. FBB fixes
that: when the source side is too small, it merges that whole side (plus one cell next to
the cut) into the source and pushes more flow; when it is too big, it does the same on the
sink side. It stops as soon as the side sizes are legal.

Each net is kept whole with Lawler's net model (1973): the net becomes two nodes joined by
one edge of capacity 1, and its cells connect to them by edges of unlimited capacity. A cut
through that one edge costs exactly 1, so the flow value equals the number of cut nets.
"""
import random
import sys
import time
from collections import deque

from common import read_netlist, cut_size, limits

INF = 10 ** 9


class FlowNet:
    """Residual graph as adjacency lists of edge indices; edge i and i ^ 1 are a pair."""

    def __init__(self, cells, nets):
        self.index = {c: i for i, c in enumerate(cells)}
        self.n_cells = len(cells)
        self.size = len(cells) + 2 * len(nets)
        self.adj = [[] for _ in range(self.size)]
        self.to, self.cap = [], []
        for k, members in enumerate(nets.values()):
            a, b = len(cells) + 2 * k, len(cells) + 2 * k + 1
            self.add(a, b, 1)
            for c in members:
                self.add(self.index[c], a, INF)
                self.add(b, self.index[c], INF)

    def add(self, u, v, cap):
        self.adj[u].append(len(self.to)); self.to.append(v); self.cap.append(cap)
        self.adj[v].append(len(self.to)); self.to.append(u); self.cap.append(0)

    def augment(self, source, sink):
        """Push flow along shortest paths from any source node to any sink node until none is left."""
        pushed = 0
        while True:
            parent = {u: None for u in source}
            queue = deque(source)
            end = None
            while queue and end is None:
                u = queue.popleft()
                for e in self.adj[u]:
                    v = self.to[e]
                    if self.cap[e] > 0 and v not in parent:
                        parent[v] = e
                        if v in sink:
                            end = v
                            break
                        queue.append(v)
            if end is None:
                return pushed
            path, v = [], end
            while parent[v] is not None:
                path.append(parent[v]); v = self.to[parent[v] ^ 1]
            amount = min(self.cap[e] for e in path)
            for e in path:
                self.cap[e] -= amount
                self.cap[e ^ 1] += amount
            pushed += amount

    def reachable(self, source):
        seen = set(source)
        queue = deque(source)
        while queue:
            u = queue.popleft()
            for e in self.adj[u]:
                v = self.to[e]
                if self.cap[e] > 0 and v not in seen:
                    seen.add(v); queue.append(v)
        return seen


def fbb_once(cells, nets, rng):
    """One FBB run from a random source cell and sink cell; returns side (cell -> 0/1)."""
    lo, hi = limits(len(cells))
    g = FlowNet(cells, nets)
    s, t = rng.sample(range(len(cells)), 2)
    source, sink = {s}, {t}
    while True:
        g.augment(source, sink)
        x = {u for u in g.reachable(source) if u < g.n_cells}
        if lo <= len(x) <= hi:
            return {c: 0 if g.index[c] in x else 1 for c in cells}
        # Cells next to the cut: cells outside x on a net that also has a cell in x.
        border_out, border_in = set(), set()
        for members in nets.values():
            ids = [g.index[c] for c in members]
            inside = [u for u in ids if u in x]
            if inside and len(inside) < len(ids):
                border_out.update(u for u in ids if u not in x)
                border_in.update(inside)
        if len(x) < lo:
            source |= x
            pick = sorted(border_out - sink) or sorted(set(range(g.n_cells)) - x - sink)
            source.add(rng.choice(pick))
        else:
            rest = set(range(g.n_cells)) - x
            sink |= rest
            pick = sorted(border_in - source) or sorted(x - source)
            sink.add(rng.choice(pick))


def fbb(cells, nets, tries=10, seed=1):
    """Best of several FBB runs; returns (side, cut)."""
    rng = random.Random(seed)
    best = None
    for _ in range(tries):
        side = fbb_once(cells, nets, rng)
        cut = cut_size(nets, side)
        if best is None or cut < best[1]:
            best = (side, cut)
    return best


def min_cut_lower_bound(cells, nets):
    """Cheapest cut with no size rule: min over t of maxflow(first cell, t). No balanced split can beat it."""
    best = None
    for t in range(1, len(cells)):
        g = FlowNet(cells, nets)
        flow = g.augment({0}, {t})
        best = flow if best is None else min(best, flow)
        if best == 0:
            break
    return best


if __name__ == "__main__":
    cells, nets, _ = read_netlist(sys.argv[1])
    tries = int(sys.argv[2]) if len(sys.argv) > 2 else 10
    start = time.time()
    side, cut = fbb(cells, nets, tries)
    print(f"FBB best of {tries}: cut {cut}, "
          f"PART0 {sum(1 for c in cells if side[c] == 0)} cells, {time.time() - start:.2f} s")
    print(f"unconstrained min cut (lower bound): {min_cut_lower_bound(cells, nets)}")
