"""Generate a random netlist with a hidden good split, in the course's input format.

    python3 experiments/gen.py CELLS [SEED] > file.txt

Cells are split into two hidden groups of random size (35% to 65% of the cells). Most nets
stay inside one group; a few cross. Nets have 2 to 6 cells. Names are shuffled so they say
nothing about the groups.
"""
import random
import sys


def generate(n, seed=1, nets_per_cell=1.3, cross_share=0.06):
    rng = random.Random(seed)
    names = [f"v{i:04d}" for i in range(n)]
    rng.shuffle(names)
    k = int(n * rng.uniform(0.35, 0.65))
    groups = [names[:k], names[k:]]
    lines = [".cells " + " ".join(sorted(names))]
    for i in range(int(n * nets_per_cell)):
        size = rng.choice([2, 2, 2, 3, 3, 4, 5, 6])
        if rng.random() < cross_share:
            members = rng.sample(groups[0], 1) + rng.sample(groups[1], size - 1)
        else:
            g = groups[0] if rng.random() < len(groups[0]) / n else groups[1]
            members = rng.sample(g, min(size, len(g)))
        lines.append(f".net e{i:05d} " + " ".join(members))
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    n = int(sys.argv[1])
    seed = int(sys.argv[2]) if len(sys.argv) > 2 else 1
    sys.stdout.write(generate(n, seed))
