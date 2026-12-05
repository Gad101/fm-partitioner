"""The first fm_pass of run.py, before gain buckets: kept to time against the bucket version."""
import math

from common import cut_size


def scan_gain(cell, side, nets, cell_nets):
    g = 0
    for n in cell_nets[cell]:
        same = sum(1 for c in nets[n] if side[c] == side[cell])
        if same == 1:
            g += 1
        if same == len(nets[n]):
            g -= 1
    return g


def scan_pass(cells, nets, side):
    """One FM pass with no buckets: every move rescans all free cells and works out each gain from scratch."""
    n = len(cells)
    lo, hi = math.floor(0.4 * n), math.ceil(0.6 * n)
    cell_nets = {c: [] for c in cells}
    for name, members in nets.items():
        for c in members:
            cell_nets[c].append(name)

    size = [0, 0]
    for c in cells:
        size[side[c]] += 1

    free = sorted(cells)
    cut = cut_size(nets, side)
    best_cut, best_k, moves = cut, 0, []
    while True:
        best = None
        for c in free:
            s = side[c]
            if size[s] - 1 < lo or size[1 - s] + 1 > hi:
                continue
            g = scan_gain(c, side, nets, cell_nets)
            # free is sorted, so strict > keeps the first name on a gain tie.
            if best is None or g > best[0]:
                best = (g, c)
        if best is None:
            break
        g, c = best
        size[side[c]] -= 1
        side[c] = 1 - side[c]
        size[side[c]] += 1
        free.remove(c)
        moves.append(c)
        cut -= g
        if cut < best_cut:
            best_cut, best_k = cut, len(moves)

    for c in moves[best_k:]:
        side[c] = 1 - side[c]
    return cut_size(nets, side)
