"""Simulated annealing over single-cell moves (Kirkpatrick, Gelatt and Vecchi, Science 1983).

    python3 experiments/sa.py FILE [SEED]

Start from a random balanced split. Repeatedly pick a random cell and move it to the other
side if the balance allows. A move that lowers the cut is always taken; a move that raises it
by d is taken with probability exp(-d / T). The temperature T starts high, so early on almost
anything is accepted, and is lowered a little after every round, so the search settles.
The best legal split seen is returned.
"""
import math
import random
import sys
import time

from common import read_netlist, cut_size, limits, cell_nets_of


def anneal(cells, nets, seed=1, t_start=2.0, t_end=0.05, cooling=0.95, moves_per_cell=10):
    rng = random.Random(seed)
    lo, hi = limits(len(cells))
    order = list(cells)
    rng.shuffle(order)
    side = {c: 0 if i < len(order) // 2 else 1 for i, c in enumerate(order)}
    size = [sum(1 for c in cells if side[c] == 0)]
    size.append(len(cells) - size[0])
    cell_nets = cell_nets_of(cells, nets)
    # count[n][s] = cells of net n on side s, so a move's effect is found from its own nets only.
    count = {n: [0, 0] for n in nets}
    for n, members in nets.items():
        for c in members:
            count[n][side[c]] += 1

    def delta(c):
        """How much the cut would rise if c moved."""
        s, d = side[c], 0
        for n in cell_nets[c]:
            if count[n][s] == len(nets[n]):
                d += 1          # net lies on c's side: moving c breaks it
            elif count[n][s] == 1:
                d -= 1          # c is the last cell on its side: moving c heals it
        return d

    cut = cut_size(nets, side)
    best_cut, best_side = cut, dict(side)
    temp = t_start
    while temp > t_end:
        for _ in range(moves_per_cell * len(cells)):
            c = rng.choice(cells)
            s = side[c]
            if size[s] - 1 < lo or size[1 - s] + 1 > hi:
                continue
            d = delta(c)
            if d <= 0 or rng.random() < math.exp(-d / temp):
                for n in cell_nets[c]:
                    count[n][s] -= 1
                    count[n][1 - s] += 1
                side[c] = 1 - s
                size[s] -= 1
                size[1 - s] += 1
                cut += d
                if cut < best_cut:
                    best_cut, best_side = cut, dict(side)
        temp *= cooling
    return best_side, best_cut


if __name__ == "__main__":
    cells, nets, _ = read_netlist(sys.argv[1])
    seed = int(sys.argv[2]) if len(sys.argv) > 2 else 1
    start = time.time()
    side, cut = anneal(cells, nets, seed)
    assert cut == cut_size(nets, side)
    print(f"SA seed {seed}: cut {cut}, PART0 {sum(1 for c in cells if side[c] == 0)} cells, "
          f"{time.time() - start:.2f} s")
