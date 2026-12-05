# Experiments

Code for the alternatives study. Standard library only; run from the repository root.

| File | What it does | How to run |
|---|---|---|
| `gen.py` | Makes a random netlist with a hidden good split (nets of 2 to 6 cells, shuffled names). | `python3 experiments/gen.py 1000 7 > big.txt` (cells, seed) |
| `fbb.py` | FBB, flow-based balanced bipartition (Yang and Wong, ICCAD 1994), with Lawler's net model so each net stays whole. Also prints the unconstrained min cut, a lower bound for any balanced split. | `python3 experiments/fbb.py FILE [TRIES]` |
| `sa.py` | Simulated annealing over single-cell moves (Kirkpatrick, Gelatt and Vecchi, 1983). | `python3 experiments/sa.py FILE [SEED]` |
| `compare.py` | Runs FM (from `run.py`), SA, FBB and FBB followed by FM on part12, part40 and generated netlists of 100 to 1600 cells, 10 seeds each. | `python3 experiments/compare.py [RUNS]` |
| `report.py` | The handout's report items 1-5: cut after every move of one pass, cut after each pass, 10 random starts, nets split into graph edges, and the time of one pass on 1,000 to 32,000 cells (gain buckets against the plain scan). | `python3 experiments/report.py` |
| `scan_pass.py` | The first `fm_pass`, before gain buckets: rescans every free cell per move. Used by `report.py` for timing. | (imported) |
| `common.py` | Shared helpers; reuses the reader, cut count and FM from `run.py`. | (imported) |

`compare.py` writes to `experiments/results/`:

- `compare.md` and `compare.csv`: best, median and worst cut and median time for every input and method;
- `cut.svg`: median cut against netlist size;
- `time.svg`: median run time against netlist size, on log-log axes, so the slope shows how time grows;
- `netlists/`: the generated inputs, so the runs can be repeated.

`compare.py` expects the course pack's public tests at `../option3_fm/tests/fm/visible/`, next to the repository folder; without them it runs only the generated netlists.

`report.py` writes `results/report.md`, `results/report_1_moves.svg` and `results/report_5_time.svg`, and adds `gen1000.txt` to `gen32000.txt` to `results/netlists/`.
