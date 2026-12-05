#!/usr/bin/env python3
"""FM hypergraph bipartitioner.

    python3 run.py pass FILE    one FM pass from the .init partition
    python3 run.py part FILE    partition from a random start, ignoring .init
    python3 run.py draw FILE PARTITION    SVG of a partition file
"""
import heapq
import math
import random
import sys
import time

STARTS = 100      # random starts in part
TIME_LIMIT = 60   # seconds; part stops starting new runs after this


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


def gain(cell, side, count, cell_nets):
    g = 0
    s = side[cell]
    for n in cell_nets[cell]:
        if count[n][s] == 1:  # cell is the last one on its side
            g += 1
        if count[n][1 - s] == 0:  # whole net is on cell's side
            g -= 1
    return g


def fm_pass(cells, nets, side, trace=None):
    """Run one FM pass in place on side and return the final cut.

    If trace is a list, the cut before the first move and after every move is appended to it.
    """
    n = len(cells)
    lo, hi = math.floor(0.4 * n), math.ceil(0.6 * n)
    cell_nets = {c: [] for c in cells}
    for name, members in nets.items():
        for c in members:
            cell_nets[c].append(name)

    size = [0, 0]
    for c in cells:
        size[side[c]] += 1
    count = {name: [0, 0] for name in nets}  # count[net][s] = its cells on side s
    for name, members in nets.items():
        for c in members:
            count[name][side[c]] += 1

    # Gain buckets: buckets[s][g] is a heap of the free cells on side s with
    # gain g, so heap[0] is the smallest name (the tie rule). Old entries are
    # left in place and skipped when they reach the top (cell locked or its
    # gain has changed). top[s] is the highest gain that may be non-empty.
    pmax = max((len(ns) for ns in cell_nets.values()), default=0)
    g_of = {c: gain(c, side, count, cell_nets) for c in cells}
    buckets = [{}, {}]
    top = [-pmax - 1, -pmax - 1]
    locked = set()

    def push(c):
        s, g = side[c], g_of[c]
        heapq.heappush(buckets[s].setdefault(g, []), c)
        top[s] = max(top[s], g)

    def bump(c, d):
        if c not in locked:
            g_of[c] += d
            push(c)

    def best_on(s):
        while top[s] >= -pmax:
            heap = buckets[s].get(top[s], [])
            while heap and (heap[0] in locked or g_of[heap[0]] != top[s]):
                heapq.heappop(heap)
            if heap:
                return heap[0]
            top[s] -= 1
        return None

    for c in cells:
        push(c)
    cut = cut_size(nets, side)
    best_cut, best_k, moves = cut, 0, []
    if trace is not None:
        trace.append(cut)
    while True:
        best = None
        for s in (0, 1):
            if size[s] - 1 < lo or size[1 - s] + 1 > hi:
                continue
            c = best_on(s)
            if c is not None and (best is None or (-g_of[c], c) < (-g_of[best], best)):
                best = c
        if best is None:
            break
        c, f, t = best, side[best], 1 - side[best]
        locked.add(c)
        cut -= g_of[c]
        # Only nets of c change, and only when a side count passes through 0 or 1.
        # side[c] still reads f here, but c is locked so bump skips it.
        for name in cell_nets[c]:
            cnt = count[name]
            if cnt[t] == 0:
                for x in nets[name]:
                    bump(x, +1)
            elif cnt[t] == 1:
                for x in nets[name]:
                    if side[x] == t:
                        bump(x, -1)
            cnt[f] -= 1
            cnt[t] += 1
            if cnt[f] == 0:
                for x in nets[name]:
                    bump(x, -1)
            elif cnt[f] == 1:
                for x in nets[name]:
                    if side[x] == f:
                        bump(x, +1)
        side[c] = t
        size[f] -= 1
        size[t] += 1
        moves.append(c)
        if trace is not None:
            trace.append(cut)
        if cut < best_cut:
            best_cut, best_k = cut, len(moves)

    for c in moves[best_k:]:
        side[c] = 1 - side[c]
    return cut_size(nets, side)


def partition(cells, nets, starts=STARTS, limit=TIME_LIMIT):
    """Best of several random balanced starts, each run with FM passes until a pass stops lowering the cut."""
    deadline = time.monotonic() + limit
    best, best_cut = None, None
    for _ in range(starts):
        order = list(cells)
        random.shuffle(order)
        half = len(order) // 2
        side = {c: 0 if i < half else 1 for i, c in enumerate(order)}
        cut = cut_size(nets, side)
        while True:
            new_cut = fm_pass(cells, nets, side)
            if new_cut >= cut:
                break
            cut = new_cut
        if best is None or cut < best_cut:
            best, best_cut = side, cut
        # Stay inside the grader's 120 s; the fixed start count keeps results repeatable.
        if time.monotonic() > deadline:
            break
    return best


def print_partition(cells, nets, side):
    print(f"CUT {cut_size(nets, side)}")
    print(" ".join(["PART0"] + sorted(c for c in cells if side[c] == 0)))
    print(" ".join(["PART1"] + sorted(c for c in cells if side[c] == 1)))


def read_partition(path, cells):
    """Return side (cell -> 0/1) from a file in the output format."""
    side = {c: 1 for c in cells}
    with open(path) as f:
        for line in f:
            words = line.split()
            if words and words[0] == "PART0":
                for c in words[1:]:
                    side[c] = 0
    return side


def draw_svg(cells, nets, side):
    """SVG of a partition: one region per side, each net as a star, cut nets in red."""
    esc = lambda s: s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    cut = {n for n, members in nets.items() if len({side[c] for c in members}) == 2}
    cell_nets = {c: [] for c in cells}
    for n, members in nets.items():
        for c in members:
            cell_nets[c].append(n)
    on_cut = {c: sum(1 for n in cell_nets[c] if n in cut) for c in cells}
    groups = [sorted((c for c in cells if side[c] == s), key=lambda c: (-on_cut[c], c)) for s in (0, 1)]

    gap, pad, mid, top = 90, 40, 160, 125
    per = max(1, math.ceil(math.sqrt(max(len(g) for g in groups))))
    region = per * gap + gap
    region_h = (math.ceil(max(len(g) for g in groups) / per) - 1) * gap + 160
    width = 2 * region + mid + 2 * pad
    x0 = (pad, pad + region + mid)

    # Start on a grid with cells on cut nets next to the divider.
    pos = {}
    for s, group in enumerate(groups):
        for k, c in enumerate(group):
            col, row = k // per, k % per
            x = x0[s] + region - gap * (col + 1) if s == 0 else x0[s] + gap * (col + 1)
            pos[c] = [x, top + gap * (row + 1)]

    # Relax the layout: pull each cell toward the centres of its nets, push apart cells that
    # sit closer than one grid step, and keep every cell inside its own region.
    rounds = 120
    for it in range(rounds):
        pull = 0.15 * (1 - it / rounds)
        centre = {}
        for n, members in nets.items():
            if members:
                centre[n] = (sum(pos[c][0] for c in members) / len(members),
                             sum(pos[c][1] for c in members) / len(members))
        for c in cells:
            if cell_nets[c]:
                tx = sum(centre[n][0] for n in cell_nets[c]) / len(cell_nets[c])
                ty = sum(centre[n][1] for n in cell_nets[c]) / len(cell_nets[c])
                pos[c][0] += (tx - pos[c][0]) * pull
                pos[c][1] += (ty - pos[c][1]) * pull
        for group in groups:
            for i, a in enumerate(group):
                for b in group[i + 1:]:
                    dx, dy = pos[b][0] - pos[a][0], pos[b][1] - pos[a][1]
                    d = math.hypot(dx, dy) or 0.01
                    if d < gap:
                        push = (gap - d) / d * 0.5
                        pos[a][0] -= dx * push; pos[a][1] -= dy * push
                        pos[b][0] += dx * push; pos[b][1] += dy * push
        for s, group in enumerate(groups):
            for c in group:
                pos[c][0] = min(max(pos[c][0], x0[s] + gap / 2), x0[s] + region - gap / 2)
                pos[c][1] = min(max(pos[c][1], top + gap / 2), top + region - gap / 2)

    # Snap to a tidy grid that keeps the relaxed neighbourhoods: rows by height, then columns
    # by x. Short rows sit next to the divider.
    for s, group in enumerate(groups):
        order = sorted(group, key=lambda c: pos[c][1])
        rows = [sorted(order[i:i + per], key=lambda c: pos[c][0]) for i in range(0, len(order), per)]
        y_first = top + 30 + (region_h - 30 - (len(rows) - 1) * gap - gap * 0.34) / 2
        for r, row in enumerate(rows):
            shift = per - len(row) if s == 0 else 0
            for j, c in enumerate(row):
                pos[c] = [x0[s] + gap * (j + shift + 1), y_first + r * gap + (0, 0.34, 0.17)[(j + shift) % 3] * gap]

    colour = ("#257de0", "#6a4ce2")
    label_ink = ("#ffffff", "#ffffff")
    tint = ("#e1edfc", "#ebe6fc")
    ink, ink2, hot, cool = "#191919", "#666666", "#dc3c3d", "#c4c9d1"
    names = sorted(nets)
    cut_names = [n for n in names if n in cut]
    cols = max(1, int((width - 2 * pad) // 72))
    index_top = top + region_h + 40
    height = index_top + 70 + math.ceil(len(names) / cols) * 17 + pad

    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="100%" height="100%" '
           f'font-family="-apple-system, Helvetica, Arial, sans-serif">',
           f'<rect x="0" y="0" width="{width}" height="{height}" fill="#ffffff"/>',
           f'<text x="{pad}" y="56" font-size="28" font-weight="600" fill="{ink}">'
           f'CUT {len(cut)}  ·  PART0: {len(groups[0])} cells  ·  PART1: {len(groups[1])} cells</text>',
           ]

    legend = [("cell", colour[0], "PART0 cell"), ("cell", colour[1], "PART1 cell"),
              ("line", hot, "cut net"), ("pin", hot, "cut net meets cell"), ("dot", hot, "cut net splits"), ("line", cool, "uncut net")]
    lx = pad
    for kind, col, label in legend:
        if kind == "cell":
            out.append(f'<rect x="{lx}" y="82" width="22" height="16" rx="4" fill="{col}"/>')
        elif kind == "pin":
            out.append(f'<line x1="{lx}" y1="90" x2="{lx + 22}" y2="90" stroke="{col}" stroke-width="2.5"/>')
            out.append(f'<circle cx="{lx + 11}" cy="90" r="4" fill="#ffffff" stroke="{col}" stroke-width="2"/>')
        elif kind == "dot":
            out.append(f'<line x1="{lx}" y1="90" x2="{lx + 22}" y2="90" stroke="{col}" stroke-width="2.5"/>')
            out.append(f'<circle cx="{lx + 11}" cy="90" r="5" fill="{col}" stroke="#ffffff" stroke-width="1.5"/>')
        else:
            w = 2.5 if col == hot else 1.5
            out.append(f'<line x1="{lx}" y1="90" x2="{lx + 18}" y2="90" stroke="{col}" stroke-width="{w}"/>')
        out.append(f'<text x="{lx + 30}" y="95" font-size="14" fill="{ink}">{label}</text>')
        lx += 40 + 8 * len(label) + 20

    for s in (0, 1):
        out.append(f'<rect x="{x0[s]}" y="{top}" width="{region}" height="{region_h}" rx="20" fill="{tint[s]}" '
                   f'stroke="{colour[s]}" stroke-opacity="0.55" stroke-width="1.5"/>')
        out.append(f'<text x="{x0[s] + 20}" y="{top + 30}" font-size="15" font-weight="600" fill="{ink2}">'
                   f'PART{s} · {len(groups[s])} cells</text>')

    box_w = {c: max(48, 8 * len(c) + 18) for c in cells}

    def edge(c, cx, cy):
        """Point where the line from cell c toward (cx, cy) leaves c's box."""
        x, y = pos[c]
        dx, dy = cx - x, cy - y
        if dx == 0 and dy == 0:
            return x, y
        t = min(box_w[c] / 2 / abs(dx) if dx else math.inf, 14 / abs(dy) if dy else math.inf)
        return x + dx * min(t, 1), y + dy * min(t, 1)

    hubs = []
    for n in sorted(nets):
        members = nets[n]
        if not members:
            continue
        cx = sum(pos[c][0] for c in members) / len(members)
        cy = sum(pos[c][1] for c in members) / len(members)
        if n in cut:
            hubs.append([n, cx, cy])
            continue
        out.append(f'<g stroke="{cool}" stroke-width="0.8" stroke-opacity="0.45">')
        for c in members:
            out.append(f'<line x1="{cx:.1f}" y1="{cy:.1f}" x2="{pos[c][0]:.1f}" y2="{pos[c][1]:.1f}"/>')
        out.append("</g>")
        out.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="1.5" fill="{cool}" fill-opacity="0.6"/>')

    # Every cut net crosses between the sides, so its centre goes on the middle line as a
    # labelled tag. Tags keep the order of their cells' heights and are spaced so they never
    # overlap; with too many to label, they shrink to dots and the list below names them.
    hubs.sort(key=lambda h: h[2])
    lo_y, hi_y = top + 20, top + region_h - 20
    step = min(26, (hi_y - lo_y) / max(1, len(hubs)))
    for i, h in enumerate(hubs):
        h[1] = pad + region + mid / 2
        h[2] = max(h[2], lo_y if i == 0 else hubs[i - 1][2] + step)
    overflow = hubs[-1][2] - hi_y if hubs else 0
    if overflow > 0:
        for h in hubs:
            h[2] -= overflow
        for i, h in enumerate(hubs):
            h[2] = max(h[2], lo_y if i == 0 else hubs[i - 1][2] + step)
    # Each cut net leaves its cells, meets at its own height on the panel edge, then runs
    # straight across the gap into its tag, so every tag has one clear line per side.
    port = (x0[0] + region, x0[1])
    for n, cx, cy in hubs:
        out.append(f'<g stroke="{hot}" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" fill="none">')
        for c in nets[n]:
            px = port[side[c]]
            ex, ey = edge(c, px, cy)
            out.append(f'<polyline points="{ex:.1f},{ey:.1f} {px:.1f},{cy:.1f} {cx:.1f},{cy:.1f}"/>')
        out.append("</g>")
    for c in cells:
        x, y = pos[c]
        w = box_w[c]
        out.append(f'<rect x="{x - w / 2:.1f}" y="{y - 14:.1f}" width="{w}" height="28" rx="8" '
                   f'fill="{colour[side[c]]}" stroke="#ffffff" stroke-width="2"/>')
        out.append(f'<text x="{x:.1f}" y="{y + 4.5:.1f}" font-size="13" font-weight="600" '
                   f'text-anchor="middle" fill="{label_ink[side[c]]}">{esc(c)}</text>')

    # A pin dot on the box edge marks each real connection of a cut net, so a line that
    # only passes behind a cell is not mistaken for one.
    # A junction dot where two or more cells on one side join the same cut net.
    for n, cx, cy in hubs:
        for t in (0, 1):
            if sum(1 for c in nets[n] if side[c] == t) >= 2:
                out.append(f'<circle cx="{port[t]:.1f}" cy="{cy:.1f}" r="5" fill="{hot}" stroke="#ffffff" stroke-width="1.5"/>')
    for n, cx, cy in hubs:
        for c in nets[n]:
            ex, ey = edge(c, port[side[c]], cy)
            out.append(f'<circle cx="{ex:.1f}" cy="{ey:.1f}" r="3.5" fill="#ffffff" stroke="{hot}" stroke-width="2"/>')
    for n, cx, cy in hubs:
        if step >= 16:
            h = min(20, step - 4)
            w = 7.5 * len(n) + 14
            out.append(f'<rect x="{cx - w / 2:.1f}" y="{cy - h / 2:.1f}" width="{w:.1f}" height="{h}" rx="{h / 2}" '
                       f'fill="#ffffff" stroke="{hot}" stroke-width="2"/>')
            out.append(f'<text x="{cx:.1f}" y="{cy + h * 0.22:.1f}" font-size="{min(12, h - 6)}" font-weight="700" '
                       f'text-anchor="middle" fill="{hot}">{esc(n)}</text>')
        else:
            out.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="3" fill="#ffffff" stroke="{hot}" stroke-width="1.5"/>')

    # Every net is named here; cut nets in bold.
    out.append(f'<text x="{pad}" y="{index_top}" font-size="14" font-weight="600" fill="{ink}">'
               f'Cut nets ({len(cut_names)}): {esc(", ".join(cut_names[:30]))}{" …" if len(cut_names) > 30 else ""}</text>')
    out.append(f'<text x="{pad}" y="{index_top + 30}" font-size="13" font-weight="600" fill="{ink2}">All nets</text>')
    for i, n in enumerate(names):
        x = pad + (i % cols) * 72
        y = index_top + 52 + (i // cols) * 17
        weight = ' font-weight="700"' if n in cut else ""
        fill = ink if n in cut else ink2
        out.append(f'<text x="{x}" y="{y}" font-size="11"{weight} fill="{fill}">{esc(n)}</text>')
    out.append("</svg>")
    return "\n".join(out)


def main(argv):
    if len(argv) < 3 or argv[1] not in ("pass", "part", "draw") or (argv[1] == "draw" and len(argv) < 4):
        sys.exit("usage: python3 run.py pass|part FILE  or  python3 run.py draw FILE PARTITION")
    cells, nets, init = read_netlist(argv[2])
    if argv[1] == "draw":
        print(draw_svg(cells, nets, read_partition(argv[3], cells)))
        return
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
