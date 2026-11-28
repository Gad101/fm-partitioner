#!/usr/bin/env python3
"""FM hypergraph bipartitioner.

    python3 run.py pass FILE    one FM pass from the .init partition
    python3 run.py part FILE    partition from a random start, ignoring .init
"""
import math
import random
import sys


def read_netlist(path):
    """Return (cells, nets, init) where nets maps name -> list of cells."""
    tokens = []
    with open(path) as f:
        for line in f:
            tokens.extend(line.split("#")[0].split())

    cells, nets, init = [], {}, []
    key, cur = None, None
    for tok in tokens:
        if tok.startswith("."):
            key, cur = tok, None
            continue
        if key == ".cells":
            cells.append(tok)
        elif key == ".net":
            if cur is None:
                cur = tok
                nets[cur] = []
            else:
                nets[cur].append(tok)
        elif key == ".init":
            init.append(tok)
    return cells, nets, init


def cut_size(nets, side):
    return sum(1 for members in nets.values() if len({side[c] for c in members}) == 2)


def gain(cell, side, nets, cell_nets):
    g = 0
    for n in cell_nets[cell]:
        same = sum(1 for c in nets[n] if side[c] == side[cell])
        if same == 1:
            g += 1
        if same == len(nets[n]):
            g -= 1
    return g


def fm_pass(cells, nets, side):
    """Run one FM pass in place on side and return the final cut."""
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
            g = gain(c, side, nets, cell_nets)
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


def partition(cells, nets):
    """Random balanced start, then FM passes until a pass stops lowering the cut."""
    order = list(cells)
    random.shuffle(order)
    half = len(order) // 2
    side = {c: 0 if i < half else 1 for i, c in enumerate(order)}
    cut = cut_size(nets, side)
    while True:
        new_cut = fm_pass(cells, nets, side)
        if new_cut >= cut:
            return side
        cut = new_cut


def print_partition(cells, nets, side):
    print(f"CUT {cut_size(nets, side)}")
    print(" ".join(["PART0"] + sorted(c for c in cells if side[c] == 0)))
    print(" ".join(["PART1"] + sorted(c for c in cells if side[c] == 1)))


def main(argv):
    if len(argv) < 3 or argv[1] not in ("pass", "part"):
        sys.exit("usage: python3 run.py pass|part FILE")
    cells, nets, init = read_netlist(argv[2])
    if argv[1] == "pass":
        in_init = set(init)
        side = {c: 0 if c in in_init else 1 for c in cells}
        fm_pass(cells, nets, side)
    else:
        random.seed(1)  # repeatable results between runs
        side = partition(cells, nets)
    print_partition(cells, nets, side)


if __name__ == "__main__":
    main(sys.argv)
