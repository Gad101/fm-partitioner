# AI use

## 1. The `pass` command

- **Date:** 2026-11-26
- **Tool:** Claude Opus 5.5
- **What was asked:** "I am not familiar with Python. Turn this logic into Python and explain to me every line."
- **The logic given:**
  1. Read the netlist: the `.cells`, `.net` and `.init` lines.
  2. Put the `.init` cells in PART0 and every other cell in PART1.
  3. Run one FM pass:
     - Start with every cell unlocked.
     - Gain of a cell = +1 for each of its nets where it is the last cell on its side,
       and -1 for each of its nets that lies entirely on its side.
     - Repeatedly move the unlocked cell with the highest gain, then lock it.
     - Only take moves that keep each side between floor(0.4n) and ceil(0.6n) cells, where n is the
       number of cells: 0.4n rounded down is the minimum and 0.6n rounded up is the maximum
       (for example, 8 cells gives floor(3.2) = 3 and ceil(4.8) = 5, so each side holds 3 to 5 cells).
     - Break gain ties by cell name, in ascending order.
     - Stop when no unlocked cell can legally move.
     - Keep the prefix of moves with the smallest cut; on a tie, keep the shortest prefix.
  4. Print `CUT k`, `PART0 ...` and `PART1 ...`, with the names sorted.
- **What was kept:** `read_netlist`, `cut_size`, `gain`, `fm_pass`, `print_partition` and `main` in `run.py`.

## 2. The `part` command

- **Date:** 2026-11-29
- **Tool:** Claude Opus 5.5
- **What was asked:** "I am not familiar with Python. Turn this logic into Python and explain to me every line."
- **The logic given:**
  1. Ignore `.init`.
  2. Shuffle the cells, then put the first half in PART0 and the rest in PART1
     (a random balanced start, with a fixed seed so every run gives the same result).
  3. Run FM passes until a pass no longer lowers the cut.
  4. Print the result.
- **What was kept:** `partition` and the `part` branch of `main` in `run.py`.

## 3. The `draw` command

- **Date:** 2026-12-05
- **Tool:** Claude Opus 5.5
- **What was asked (first):** "Is there any simple push I can make right now? I don't want to do the part command yet." Then, yes to: write the `draw` command, `python3 run.py draw FILE PARTITION`, which prints an SVG of a partition with the two sides as separate regions, every cell named, every net drawn as a star, the cut nets standing out, and the cut and side sizes in the title.
- **What was asked (later, on the look):** "Remove subtext '40 cells. 89 nets' etc, I don't think requirements ask for this. Does it explicitly require PART0 and PART1 or can we do Part A, Part B? The boxes for Part A and B need more contrast to stand out from the background. The nets being the same color as the cells for Part B does not sit well with me."
- **What was asked (later, on reading the cut nets):** "[screenshot] They cover up the lines, you can't tell what is going where." (This led to each cut net meeting at the panel edge and running straight across the gap into its name tag.)
- **What was kept:** `read_partition`, `draw_svg` and the `draw` branch of `main` in `run.py`.

## 4. Experiments (alternatives study)

- **Date:** 2026-12-05
- **Tool:** Claude Opus 5.5
- **What was asked:** "Since AI is allowed for experiments, do the experiments." Then: "Do FBB and make a document about the story and our conversation (include citations / the paper references so I know what belongs to what), and then do simulated annealing because that was mentioned in another part of the course earlier for cell placement in a chip." Then: "Make a document to tell me the methodology you used, the results, and why exactly some were faster than others or slower. Do not do citations from memory."
- **What was kept:** everything in `experiments/`: `gen.py` (netlist generator), `fbb.py` (flow-based balanced bipartition with Lawler's net model, and the unconstrained min-cut lower bound), `sa.py` (simulated annealing), `compare.py` (runs FM, SA, FBB and FBB+FM, writes the table and charts), `common.py` and `README.md`. The results in `experiments/results/` come from running `compare.py`.

## 5. Gain buckets and side counts

- **Date:** 2026-12-05
- **Tool:** Claude Opus 5.5
- **What was asked:** "Okay do the final part of run.py. Use gain buckets, and recommend to me other optimizations." Then, on whether it runs in linear time like the paper: yes to working out the starting gains from each net's side counts.
- **The logic given:** gain buckets in `fm_pass` (one set of buckets per side, gain ties broken by the smallest name, and after each move only the gains of cells on the moved cell's nets are updated, using each net's count of cells on each side); `gain` reads those side counts instead of walking every net.
- **What was kept:** the gain buckets and side counts in `fm_pass`, and the new `gain` in `run.py`. The `pass` output was checked to be the same as before on both public cases and on 3,000 random netlists.

## 6. Many starts in `part`

- **Date:** 2026-12-05
- **Tool:** Claude Opus 5.5
- **What was asked:** "Okay for run py I need to implement the many starts logic."
- **The logic given:** run up to 100 random balanced starts, each with passes until the cut stops going down, and keep the best; stop starting new runs after 60 seconds so the grader's 120-second limit holds.
- **What was kept:** `partition`, `STARTS` and `TIME_LIMIT` in `run.py`, and `starts=1` in `experiments/compare.py` so its FM numbers stay one start per seed.

## 7. Report items

- **Date:** 2026-12-05
- **Tool:** Claude Opus 5.5
- **What was asked:** "Go" (to build report items 1, 2, 4 and 5 of the handout, after a summary of what was left).
- **What was kept:** `experiments/report.py`, `experiments/scan_pass.py` (the first `fm_pass`, before gain buckets, kept for timing), the optional `trace` list in `fm_pass` in `run.py`, and `experiments/results/report.md` with its charts.

## 8. Slides

- **Date:** 2026-12-05
- **Tool:** Claude Opus 5.5
- **What was asked:** "Do the slides and presentation, and a script at approx 2 words per second for the presentation." Later: the full deck may be text-heavy since it serves as the report.
- **What was kept:** `slides.pdf`. Every number in it comes from `run.py` and the scripts in `experiments/`; the references were checked against Crossref or the publisher's record.

## 9. Presentation

- **Date:** 2026-12-05
- **Tool:** Claude Opus 5.5
- **What was asked:** "Do the slides and presentation, and a script at approx 2 words per second for the presentation ... optimize for more graphs and images, and any supporting numbers, no text walls." Then: "Presentation add some slides or something after the end to address questions that may be brought up," and to add the output of `run.py` to the results slide.
- **What was kept:** `presentation.pdf`. Every number in it comes from `run.py` and the scripts in `experiments/`.

## 10. Hidden-test results and the 5-minute presentation

- **Date:** 2026-12-06
- **Tool:** Claude Opus 5.5
- **What was asked:** "Do everything else and adjust the presentation and script for the new time limit," after the hidden tests were released. Then: "Can you double check the 18 cut? Make sure everything is coherent and properly measured." Then: slide titles should state the point directly, in plain language.
- **What was kept:** `presentation.pdf` cut to a 5-minute talk with a live-demo slide, and the results slide in `presentation.pdf` and `slides.pdf` extended with the hidden tests (part16, skew55, part200). Every slide title in both decks was rewritten as a plain statement of its result. Every cut was recounted from the input and output files by a separate checker, and each time is the median of three runs of `run.py part`.
