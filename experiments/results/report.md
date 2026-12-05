# Report items (part40 unless stated)

## 1. Cut after every move of one pass

Random balanced start, seed 1. Chart: `report_1_moves.svg`.

Cut after move 0, 1, 2, ...: 51, 47, 43, 39, 36, 32, 26, 25, 22, 22, 18, 17, 15, 15, 13, 13, 12, 12, 15, 17, 18, 22, 26, 30, 33, 37, 39, 40, 41, 40, 43, 45, 46, 46, 44, 49, 43, 47, 49, 51, 51

Kept prefix: the first 16 moves, cut 12 (smallest cut, shortest prefix on a tie).

## 2. Cut after each pass of one run

| after pass | cut |
|---|---|
| start | 51 |
| 1 | 12 |
| 2 | 5 |
| 3 | 5 |

The last pass did not lower the cut, so the run stops at cut 5.

## 3. Ten random balanced starts

Each start runs passes until the cut stops going down (`partition(..., starts=1)`, seeds 1 to 10).

Cuts: 5, 7, 7, 7, 5, 5, 7, 5, 7, 5

Best 5, median 6.0, worst 7; time per start: median 0.7 ms, total 7.4 ms.

`part` as submitted (best of 100 starts): cut 5 in 0.07 s.

## 4. Nets split into graph edges

Every net of k cells becomes k(k-1)/2 two-cell edges: 89 nets become 328 edges. The same FM partitions that graph, then the real (hypergraph) cut nets of its result are counted.

| seed | cut edges (graph) | cut nets of that partition | cut nets, hypergraph FM |
|---|---|---|---|
| 1 | 10 | 5 | 5 |
| 2 | 17 | 7 | 7 |
| 3 | 11 | 6 | 7 |
| 4 | 17 | 7 | 7 |
| 5 | 10 | 5 | 5 |
| 6 | 10 | 5 | 5 |
| 7 | 17 | 7 | 7 |
| 8 | 10 | 5 | 5 |
| 9 | 17 | 7 | 7 |
| 10 | 17 | 7 | 5 |

Median cut nets: graph model 6.5, hypergraph 6.0.

## 5. Time of one pass on large netlists

Generated netlists (`gen.py`, seed = cells), one pass from a random balanced start. Chart: `report_5_time.svg`.

| cells | pins | gain buckets (s) | µs per pin | plain scan (s) |
|---|---|---|---|---|
| 1000 | 4428 | 0.006 | 1.33 | 1.06 |
| 2000 | 8677 | 0.012 | 1.42 | 4.60 |
| 4000 | 17356 | 0.027 | 1.53 | 17.47 |
| 8000 | 35096 | 0.053 | 1.51 |  |
| 16000 | 70135 | 0.121 | 1.72 |  |
| 32000 | 139698 | 0.296 | 2.12 |  |
