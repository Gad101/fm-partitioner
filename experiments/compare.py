"""Compare FM with the two alternatives (FBB and simulated annealing) on the same inputs.

    python3 experiments/compare.py [RUNS]

Inputs: the public part12 and part40, plus generated netlists of 100 to 1600 cells (gen.py).
Every method runs RUNS times (default 10) with different random seeds. For each input and
method it reports the best, median and worst cut and the median run time, and writes:

    experiments/results/compare.md    the table
    experiments/results/compare.csv   the raw rows
    experiments/results/cut.svg       median cut against netlist size
    experiments/results/time.svg      median time against netlist size (log-log)
"""
import os
import random
import statistics
import sys
import time

from common import read_netlist, cut_size, fm_pass, partition, is_balanced
import fbb
import gen
import sa

HERE = os.path.dirname(os.path.abspath(__file__))
PUBLIC = os.path.join(HERE, "..", "..", "option3_fm", "tests", "fm", "visible")
OUT = os.path.join(HERE, "results")
SIZES = [100, 200, 400, 800, 1600]


def run_fm(cells, nets, seed):
    random.seed(seed)
    return partition(cells, nets, starts=1)


def run_sa(cells, nets, seed):
    return sa.anneal(cells, nets, seed)[0]


def run_fbb(cells, nets, seed):
    return fbb.fbb(cells, nets, tries=1, seed=seed)[0]


def run_fbb_fm(cells, nets, seed):
    """FBB start, then FM passes until no gain."""
    side = run_fbb(cells, nets, seed)
    cut = cut_size(nets, side)
    while True:
        new = fm_pass(cells, nets, side)
        if new >= cut:
            return side
        cut = new


METHODS = [("FM", run_fm), ("SA", run_sa), ("FBB", run_fbb), ("FBB+FM", run_fbb_fm)]


def inputs():
    for name in ("part12", "part40"):
        path = os.path.join(PUBLIC, name + ".txt")
        if os.path.exists(path):
            cells, nets, _ = read_netlist(path)
            yield name, cells, nets
    tmp = os.path.join(OUT, "netlists")
    os.makedirs(tmp, exist_ok=True)
    for n in SIZES:
        path = os.path.join(tmp, f"gen{n}.txt")
        with open(path, "w") as f:
            f.write(gen.generate(n, seed=n))
        cells, nets, _ = read_netlist(path)
        yield f"gen{n}", cells, nets


def line_chart(path, title, ylabel, xs, series, log=False):
    """Small hand-written SVG line chart: one line per method."""
    import math
    w, h, left, right, top, bottom = 760, 440, 80, 150, 50, 60
    colours = {"FM": "#257de0", "SA": "#f47230", "FBB": "#00a888", "FBB+FM": "#6a4ce2"}
    fx = (lambda v: math.log10(v)) if log else (lambda v: v)
    fy = (lambda v: math.log10(max(v, 1e-3))) if log else (lambda v: v)
    xmin, xmax = fx(min(xs)), fx(max(xs))
    ally = [fy(v) for ys in series.values() for v in ys]
    ymin, ymax = (min(ally), max(ally)) if log else (0, max(ally) * 1.1)
    px = lambda v: left + (fx(v) - xmin) / (xmax - xmin) * (w - left - right)
    py = lambda v: h - bottom - (fy(v) - ymin) / ((ymax - ymin) or 1) * (h - top - bottom)
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" font-family="Helvetica, Arial, sans-serif">',
           f'<rect width="{w}" height="{h}" fill="#ffffff"/>',
           f'<text x="{left}" y="28" font-size="18" font-weight="600" fill="#191919">{title}</text>',
           f'<line x1="{left}" y1="{h - bottom}" x2="{w - right}" y2="{h - bottom}" stroke="#999"/>',
           f'<line x1="{left}" y1="{top}" x2="{left}" y2="{h - bottom}" stroke="#999"/>',
           f'<text x="{(left + w - right) / 2}" y="{h - 18}" font-size="13" text-anchor="middle" fill="#666">cells</text>',
           f'<text x="18" y="{(top + h - bottom) / 2}" font-size="13" text-anchor="middle" fill="#666" '
           f'transform="rotate(-90 18 {(top + h - bottom) / 2})">{ylabel}</text>']
    for x in xs:
        out.append(f'<text x="{px(x):.1f}" y="{h - bottom + 18}" font-size="12" text-anchor="middle" fill="#666">{x}</text>')
    for i in range(5):
        v = ymin + (ymax - ymin) * i / 4
        label = f"{10 ** v:.3g}" if log else f"{v:.0f}"
        y = h - bottom - i / 4 * (h - top - bottom)
        out.append(f'<line x1="{left}" y1="{y:.1f}" x2="{w - right}" y2="{y:.1f}" stroke="#eee"/>')
        out.append(f'<text x="{left - 8}" y="{y + 4:.1f}" font-size="12" text-anchor="end" fill="#666">{label}</text>')
    for k, (name, ys) in enumerate(series.items()):
        pts = " ".join(f"{px(x):.1f},{py(y):.1f}" for x, y in zip(xs, ys))
        out.append(f'<polyline points="{pts}" fill="none" stroke="{colours[name]}" stroke-width="2"/>')
        for x, y in zip(xs, ys):
            out.append(f'<circle cx="{px(x):.1f}" cy="{py(y):.1f}" r="4" fill="{colours[name]}" stroke="#fff" stroke-width="2"/>')
        out.append(f'<text x="{w - right + 12}" y="{top + 20 + k * 22}" font-size="13" fill="#191919">'
                   f'<tspan fill="{colours[name]}">■</tspan> {name}</text>')
    out.append("</svg>")
    with open(path, "w") as f:
        f.write("\n".join(out))


def main():
    runs = int(sys.argv[1]) if len(sys.argv) > 1 else 10
    os.makedirs(OUT, exist_ok=True)
    rows = []
    for name, cells, nets in inputs():
        bound = fbb.min_cut_lower_bound(cells, nets) if len(cells) <= 100 else None
        for method, fn in METHODS:
            cuts, times = [], []
            for seed in range(1, runs + 1):
                start = time.time()
                side = fn(cells, nets, seed)
                times.append(time.time() - start)
                assert is_balanced(cells, side), (name, method, seed)
                cuts.append(cut_size(nets, side))
            row = dict(input=name, cells=len(cells), method=method, best=min(cuts),
                       median=statistics.median(cuts), worst=max(cuts),
                       time=statistics.median(times), bound=bound)
            rows.append(row)
            print(f"{name:8} {method:7} best {row['best']:4} median {row['median']:6} worst {row['worst']:4} "
                  f"time {row['time']:.3f} s", flush=True)

    with open(os.path.join(OUT, "compare.csv"), "w") as f:
        f.write("input,cells,method,best,median,worst,median_time_s,unconstrained_min_cut\n")
        for r in rows:
            f.write(f"{r['input']},{r['cells']},{r['method']},{r['best']},{r['median']},{r['worst']},"
                    f"{r['time']:.4f},{'' if r['bound'] is None else r['bound']}\n")
    with open(os.path.join(OUT, "compare.md"), "w") as f:
        f.write(f"# FM against FBB and simulated annealing ({runs} seeds per method)\n\n")
        f.write("| Input | Cells | Method | Best cut | Median cut | Worst cut | Median time (s) |\n")
        f.write("|---|---|---|---|---|---|---|\n")
        for r in rows:
            f.write(f"| {r['input']} | {r['cells']} | {r['method']} | {r['best']} | {r['median']} | "
                    f"{r['worst']} | {r['time']:.3f} |\n")
        f.write("\nUnconstrained min cut (a lower bound no balanced split can beat): ")
        f.write(", ".join(f"{r['input']} = {r['bound']}" for r in rows
                          if r['bound'] is not None and r['method'] == 'FM') + ".\n")

    gen_rows = [r for r in rows if r["input"].startswith("gen")]
    xs = SIZES
    pick = lambda key: {m: [r[key] for r in gen_rows if r["method"] == m] for m, _ in METHODS}
    line_chart(os.path.join(OUT, "cut.svg"), "Median cut against netlist size", "median cut", xs, pick("median"))
    line_chart(os.path.join(OUT, "time.svg"), "Median run time against netlist size (log-log)",
               "seconds", xs, pick("time"), log=True)


if __name__ == "__main__":
    main()
