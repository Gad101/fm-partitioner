"""Report items 1-5 of the handout, on part40 (items 1-4) and generated netlists (item 5).

    python3 experiments/report.py

Writes experiments/results/report.md and the charts report_*.svg.
"""
import os
import random
import statistics
import sys
import time

from common import read_netlist, cut_size, fm_pass, partition, is_balanced
import gen
from scan_pass import scan_pass

HERE = os.path.dirname(os.path.abspath(__file__))
PART40 = os.path.join(HERE, "..", "..", "option3_fm", "tests", "fm", "visible", "part40.txt")
OUT = os.path.join(HERE, "results")
SEED = 1


def random_start(cells, seed):
    """The same random balanced start that part uses."""
    random.seed(seed)
    order = list(cells)
    random.shuffle(order)
    half = len(order) // 2
    return {c: 0 if i < half else 1 for i, c in enumerate(order)}


def svg_chart(path, title, xlabel, ylabel, series, log=False, marks=()):
    """Hand-written SVG line chart. series: {name: (colour, [(x, y), ...])}; marks: [(x, y, label)]."""
    import math
    w, h, left, right, top, bottom = 760, 420, 80, 170, 50, 60
    fx = math.log10 if log else (lambda v: v)
    xs = [fx(x) for _, pts in series.values() for x, _ in pts]
    ys = [fx(y) for _, pts in series.values() for _, y in pts]
    xmin, xmax = min(xs), max(xs)
    ymin, ymax = (min(ys), max(ys)) if log else (0, max(ys) * 1.1)
    px = lambda v: left + (fx(v) - xmin) / ((xmax - xmin) or 1) * (w - left - right)
    py = lambda v: h - bottom - (fx(v) - ymin) / ((ymax - ymin) or 1) * (h - top - bottom)
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" font-family="Helvetica, Arial, sans-serif">',
           f'<rect width="{w}" height="{h}" fill="#ffffff"/>',
           f'<text x="{left}" y="28" font-size="18" font-weight="600" fill="#191919">{title}</text>',
           f'<text x="{(left + w - right) / 2}" y="{h - 16}" font-size="13" text-anchor="middle" fill="#000">{xlabel}</text>',
           f'<text x="18" y="{(top + h - bottom) / 2}" font-size="13" text-anchor="middle" fill="#000" '
           f'transform="rotate(-90 18 {(top + h - bottom) / 2})">{ylabel}</text>']
    for i in range(5):
        v = ymin + (ymax - ymin) * i / 4
        y = h - bottom - i / 4 * (h - top - bottom)
        label = f"{10 ** v:.3g}" if log else f"{v:.0f}"
        out.append(f'<line x1="{left}" y1="{y:.1f}" x2="{w - right}" y2="{y:.1f}" stroke="#eee"/>')
        out.append(f'<text x="{left - 8}" y="{y + 4:.1f}" font-size="12" text-anchor="end" fill="#000">{label}</text>')
    xticks = sorted({x for _, pts in series.values() for x, _ in pts})
    if len(xticks) > 12:
        xticks = xticks[::max(1, len(xticks) // 8)]
    for x in xticks:
        out.append(f'<text x="{px(x):.1f}" y="{h - bottom + 18}" font-size="12" text-anchor="middle" fill="#000">{x:g}</text>')
    out.append(f'<line x1="{left}" y1="{h - bottom}" x2="{w - right}" y2="{h - bottom}" stroke="#000"/>')
    out.append(f'<line x1="{left}" y1="{top}" x2="{left}" y2="{h - bottom}" stroke="#000"/>')
    for k, (name, (colour, pts)) in enumerate(series.items()):
        line = " ".join(f"{px(x):.1f},{py(y):.1f}" for x, y in pts)
        out.append(f'<polyline points="{line}" fill="none" stroke="{colour}" stroke-width="2"/>')
        for x, y in pts:
            out.append(f'<circle cx="{px(x):.1f}" cy="{py(y):.1f}" r="3.5" fill="{colour}" stroke="#fff" stroke-width="1.5"/>')
        out.append(f'<text x="{w - right + 12}" y="{top + 20 + k * 22}" font-size="13" fill="#191919">'
                   f'<tspan fill="{colour}">■</tspan> {name}</text>')
    for x, y, label in marks:
        out.append(f'<line x1="{px(x):.1f}" y1="{top}" x2="{px(x):.1f}" y2="{h - bottom}" stroke="#d6336c" stroke-dasharray="5 4"/>')
        out.append(f'<circle cx="{px(x):.1f}" cy="{py(y):.1f}" r="7" fill="none" stroke="#d6336c" stroke-width="2.5"/>')
        out.append(f'<text x="{px(x) + 10:.1f}" y="{top + 16}" font-size="13" fill="#d6336c">{label}</text>')
    out.append("</svg>")
    with open(os.path.join(OUT, path), "w") as f:
        f.write("\n".join(out))


def item1(cells, nets):
    side = random_start(cells, SEED)
    trace = []
    fm_pass(cells, nets, side, trace)
    keep = trace.index(min(trace))
    svg_chart("report_1_moves.svg", "part40: cut after every move of one pass", "moves made", "cut",
              {"cut": ("#257de0", list(enumerate(trace)))},
              marks=[(keep, trace[keep], f"keep first {keep} moves (cut {trace[keep]})")])
    return trace, keep


def item2(cells, nets):
    side = random_start(cells, SEED)
    cuts = [cut_size(nets, side)]
    while True:
        cuts.append(fm_pass(cells, nets, side))
        if cuts[-1] >= cuts[-2]:
            return cuts


def item3(cells, nets, runs=10):
    cuts, times = [], []
    for seed in range(1, runs + 1):
        random.seed(seed)
        start = time.perf_counter()
        side = partition(cells, nets, starts=1)
        times.append(time.perf_counter() - start)
        assert is_balanced(cells, side)
        cuts.append(cut_size(nets, side))
    random.seed(1)
    start = time.perf_counter()
    side = partition(cells, nets)
    full = (cut_size(nets, side), time.perf_counter() - start)
    return cuts, times, full


def item4(cells, nets, runs=10):
    """Replace each net by edges between all its cells, partition that graph, count real cut nets."""
    edges = {}
    for name, members in nets.items():
        for i in range(len(members)):
            for j in range(i + 1, len(members)):
                edges[f"{name}:{i}-{j}"] = [members[i], members[j]]
    rows = []
    for seed in range(1, runs + 1):
        random.seed(seed)
        g_side = partition(cells, edges, starts=1)
        random.seed(seed)
        h_side = partition(cells, nets, starts=1)
        rows.append((seed, cut_size(edges, g_side), cut_size(nets, g_side), cut_size(nets, h_side)))
    return len(edges), rows


def item5(sizes=(1000, 2000, 4000, 8000, 16000, 32000), scan_max=4000):
    rows = []
    for n in sizes:
        path = os.path.join(OUT, "netlists", f"gen{n}.txt")
        if not os.path.exists(path):
            with open(path, "w") as f:
                f.write(gen.generate(n, seed=n))
        cells, nets, _ = read_netlist(path)
        pins = sum(len(m) for m in nets.values())
        side = random_start(cells, SEED)
        start = time.perf_counter()
        fm_pass(cells, nets, dict(side))
        bucket = time.perf_counter() - start
        scan = None
        if n <= scan_max:
            start = time.perf_counter()
            scan_pass(cells, nets, dict(side))
            scan = time.perf_counter() - start
        rows.append((n, pins, bucket, scan))
        print(f"item 5: {n} cells done", flush=True)
    svg_chart("report_5_time.svg", "Time of one pass (log-log)", "cells", "seconds",
              {"gain buckets": ("#257de0", [(n, b) for n, _, b, _ in rows]),
               "plain scan": ("#f47230", [(n, s) for n, _, _, s in rows if s is not None])}, log=True)
    return rows


def main():
    os.makedirs(os.path.join(OUT, "netlists"), exist_ok=True)
    cells, nets, _ = read_netlist(PART40)
    md = ["# Report items (part40 unless stated)", ""]

    trace, keep = item1(cells, nets)
    md += ["## 1. Cut after every move of one pass", "",
           f"Random balanced start, seed {SEED}. Chart: `report_1_moves.svg`.", "",
           "Cut after move 0, 1, 2, ...: " + ", ".join(map(str, trace)), "",
           f"Kept prefix: the first {keep} moves, cut {trace[keep]} (smallest cut, shortest prefix on a tie).", ""]

    cuts = item2(cells, nets)
    md += ["## 2. Cut after each pass of one run", "", "| after pass | cut |", "|---|---|"]
    md += [f"| {i if i else 'start'} | {c} |" for i, c in enumerate(cuts)]
    md += ["", f"The last pass did not lower the cut, so the run stops at cut {cuts[-1]}.", ""]

    cuts3, times3, (full_cut, full_time) = item3(cells, nets)
    md += ["## 3. Ten random balanced starts", "",
           "Each start runs passes until the cut stops going down (`partition(..., starts=1)`, seeds 1 to 10).", "",
           f"Cuts: {', '.join(map(str, cuts3))}", "",
           f"Best {min(cuts3)}, median {statistics.median(cuts3)}, worst {max(cuts3)}; "
           f"time per start: median {statistics.median(times3) * 1000:.1f} ms, total {sum(times3) * 1000:.1f} ms.", "",
           f"`part` as submitted (best of 100 starts): cut {full_cut} in {full_time:.2f} s.", ""]

    n_edges, rows4 = item4(cells, nets)
    md += ["## 4. Nets split into graph edges", "",
           f"Every net of k cells becomes k(k-1)/2 two-cell edges: {len(nets)} nets become {n_edges} edges. "
           "The same FM partitions that graph, then the real (hypergraph) cut nets of its result are counted.", "",
           "| seed | cut edges (graph) | cut nets of that partition | cut nets, hypergraph FM |", "|---|---|---|---|"]
    md += [f"| {s} | {e} | {g} | {h} |" for s, e, g, h in rows4]
    md += ["", f"Median cut nets: graph model {statistics.median(r[2] for r in rows4)}, "
           f"hypergraph {statistics.median(r[3] for r in rows4)}.", ""]

    rows5 = item5()
    md += ["## 5. Time of one pass on large netlists", "",
           "Generated netlists (`gen.py`, seed = cells), one pass from a random balanced start. Chart: `report_5_time.svg`.", "",
           "| cells | pins | gain buckets (s) | µs per pin | plain scan (s) |", "|---|---|---|---|---|"]
    md += [f"| {n} | {p} | {b:.3f} | {b / p * 1e6:.2f} | {'' if s is None else f'{s:.2f}'} |" for n, p, b, s in rows5]
    md += [""]

    with open(os.path.join(OUT, "report.md"), "w") as f:
        f.write("\n".join(md))
    print("\n".join(md))


if __name__ == "__main__":
    sys.exit(main())
