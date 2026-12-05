"""Shared helpers for the experiments: reuse the netlist reader and cut count from run.py."""
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from run import read_netlist, cut_size, fm_pass, partition  # noqa: E402,F401


def limits(n):
    """Smallest and largest legal side size for n cells."""
    return math.floor(0.4 * n), math.ceil(0.6 * n)


def is_balanced(cells, side):
    lo, hi = limits(len(cells))
    size0 = sum(1 for c in cells if side[c] == 0)
    return lo <= size0 <= hi and lo <= len(cells) - size0 <= hi


def cell_nets_of(cells, nets):
    cell_nets = {c: [] for c in cells}
    for name, members in nets.items():
        for c in members:
            cell_nets[c].append(name)
    return cell_nets
