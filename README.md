# 32 Road Networks: Fastest Python Shortest Paths

[![make.fun · u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5](https://make.fun/badge/u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5.svg)](https://make.fun/bounty/u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5)
[![rank](https://make.fun/badge/u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5/lolsjjj/makefun-road-networks-20261217/rank.svg)](https://make.fun/bounty/u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5)
[![reward](https://make.fun/badge/u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5/lolsjjj/makefun-road-networks-20261217/reward.svg)](https://make.fun/bounty/u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-32-road-networks-fastest-python-shortest-38e299b5)

Multi-source Dijkstra over up to 32 directed weighted maps (N <= 5000,
M <= 25000, up to 10 hubs, weights 0..10^6), answering per map the count of
reachable nodes and the sum of their shortest distances from the nearest hub.
`main.py` reads the only file in `$MAKEFUN_INPUT_DIR` (default `/input`) and
writes the matching file in `$MAKEFUN_OUTPUT_DIR` (default `/output`); with no
input file it falls back to stdin/stdout for the brief's sample. Python 3
standard library only, public modules only.

## Why it is faster than a plain Dijkstra

Profiling a plain `map(int, data.split())` + tuple-adjacency + `heapq`
Dijkstra shows parsing is about half the run and per-road tuple handling is
most of the rest, so the wins are stacked there:

- **Single-pass C parsing, nothing heavy to compile.** The whole file is
  parsed in one C-level pass, `list(map(int, data.split()))`. No parser
  package is imported, so the read-only grader sandbox never pays to compile
  one on every run; `heapq` is likewise imported lazily, only when a map
  actually needs the heap, so Dial/trivial maps skip its compile time too.
- **Packed integers, no tuples.** Roads are stored as `(v << 20) | w` in
  per-node lists built by zipping three strided slices of the number list
  (slices are made in C). Heap entries are `(dist << 13) | node`, so heap
  comparisons are single-int compares.
- **One Dijkstra per map**, seeded with all hubs at once — never one run
  per hub. Self-loops are dropped while building (weights are
  non-negative, so they can never help), and trivial maps (no roads, or
  every node a hub) skip building entirely.
- **Dial's bucket Dijkstra for short roads.** When a map's longest road is
  <= 16 (the zero-length-roads case), or <= 128 on a dense map (at least 3
  roads per node, e.g. grids), a circular bucket array replaces the heap:
  pushes are list appends and extraction jumps straight to the next
  non-empty bucket. Sparse maps with long jumps keep the heap so
  empty-bucket scans can never dominate. The longest road is detected by
  sampling the weights first; a long sampled road skips the full scan.

## Measured timings

Local machine, best of 15 runs per suite, in-process `solve()` time (Python
start excluded), against a plain baseline (map/int parsing, tuple adjacency,
`heapq` multi-source Dijkstra). Synthetic suites mirror the brief's map
kinds at hidden-test scale (roughly 30k-60k roads per file):

| suite | roads | baseline | this entry | speedup |
| --- | ---: | ---: | ---: | ---: |
| largest map x2 (5000 nodes, 25000 roads, 10 hubs) | 49,000 | 59.3 ms | 56.1 ms | 1.06x |
| road grids (~5000 junctions) | 34,944 | 37.0 ms | 34.3 ms | 1.08x |
| chains with shortcuts | 32,997 | 46.4 ms | 39.2 ms | 1.18x |
| dense parallel roads (20-300 nodes) | 61,000 | 49.7 ms | 39.7 ms | 1.25x |
| zero/small weights (0-5) | 48,000 | 54.8 ms | 47.6 ms | 1.15x |
| sparse, 32 maps | 26,171 | 24.0 ms | 24.7 ms | 0.97x |
| mixed maps | 38,799 | 41.9 ms | 41.4 ms | 1.01x |
| public practice example (20 maps) | - | 48.8 ms | 46.7 ms | 1.04x |

Synthetic total: 313 ms baseline vs 283 ms, about **1.11x faster**, with the
largest gains on dense parallel roads, chains, and short-weight maps where
packed edges and Dial buckets replace tuple/heap work. (In the grader, maps
that take the Dial path also save the `heapq` import compile time, which
this in-process measurement does not count.)

Correctness was checked against an independent heapq reference on 2,193
random maps (disconnected, zero weights, parallel roads, self-loops, dense,
sparse, every-node-a-hub, no roads), a 5,000-node chain whose distance sum
passes 10^13, and all three public examples.
