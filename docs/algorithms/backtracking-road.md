# Backtracking road and expansion planner

Member 2 · feature/backtracking-road

This module adapts the existing settlement backtracking routine and benchmark
harness to the shared expansion objective. The road tests use a separate
copy-per-child search to check the result and traversal counts.

## Decision rule

Call `catanlan::planBacktrackingRoad(request)` on a valid snapshot. The planner
sets Preference::Expansion internally. An empty plan recommends stopping.
An invalid player returns an empty result without searching. A nonpositive
horizon evaluates only the root.

The shared objective awards 5 × (5 + pips) per newly opened site still open
at the end and 2 × (5 + pips) per settlement built, then deducts one point per
action. A settlement is a possible action under the shared contract. For
equal scores, prefer fewer actions and then the lexicographically smallest
sequence of (type, ID).

Starting at an isolated settlement, a first road reaches an adjacent vertex
where the distance rule prevents building. Its score is −1. A second road
can reach a legal site, so the search must continue even if the current
prefix scores below the best plan.

## Search and correctness

1. Score the current path, including the option to stop immediately.
2. At the horizon return. Otherwise try the shared candidates in order,
   first 54 vertices and then 72 edges.
3. applyAction checks legality before payment. Roads require a free edge,
   a piece, one brick, one lumber and a connection to an owned building or
   an owned road through an empty intersection. An opponent blocks extension
   through that vertex. Count each failed application as one rejection.
4. Recurse on every successful action. Restore the saved hand, clear the
   previously empty slot and remove the action before visiting its sibling.

Each child therefore starts from the correct parent state. Every feasible
sequence up to the horizon appears, and every prefix is a legal stopping
point. Comparing all of them with isBetter gives the optimum under the
shared score and tie rule. No branch is pruned by score.

For maximum legal branching factor b and effective depth d, at most
N = 1 + b + ... + b^d prefixes are visited. Each expansion checks 126
candidates on the fixed board. Scoring, copying and comparing paths take
O(1 + d) per node, giving O(N × (126 + d)) time and O(d) extra space
besides the fixed snapshots, including the call stack and both paths.

## Build and test

Use an x64 Visual Studio 2022 Developer Command Prompt from the repository
root. Run these targets directly because shared CMake only registers core.

```bat
if not exist build mkdir build
cd build
cl /nologo /O2 /EHsc /std:c++17 /I../engine/include /Fe:road_test.exe ../engine/src/board.cpp ../engine/src/planning.cpp ../algorithms/backtracking/road_planner.cpp ../tests/backtracking/test_road_planner.cpp
road_test.exe
cl /nologo /O2 /EHsc /std:c++17 /I../engine/include /Fe:road_bench.exe ../benchmarks/backtracking/benchmark_road.cpp board.obj planning.obj road_planner.obj
road_bench.exe
cd ..
```

The tests cover occupied edges, disconnected placements, opponents blocking
extension, insufficient brick or lumber, the 15-road limit, no legal move,
depth limits, input preservation and a two-road route. They compare the
exact action sequence, score and counters with a traversal that copies the
state for each child and uses the same shared rules.

## Proposed comparison with Kavin

Use fixture(depth) and run in `benchmarks/backtracking/benchmark_road.cpp`
with both road planners. Use makeGame(29), player 2, a settlement at the
first endpoint of edge 0, owned road 0, hand {4,4,2,2,0}, Expansion preference
and horizons 2 through 4. Compare identical plans and scores before comparing
times. Keep the compiler, machine, rules and ordering fixed. No paired
Branch and Bound measurement has been made.

MSVC x64 /O2, one warm-up per depth, median of 21 steady-clock timings.
Timing includes state copies and search. Fixture setup and replay are
excluded. All 63 measured plans matched their warm-up and passed replay
and rescoring.

| Depth | Median µs | Visited | Expanded | Evaluated | Rejected | Bound pruned | Score | Legal |
|---:|---:|---:|---:|---:|---:|---:|---:|:---|
| 2 | 21.50 | 10 | 3 | 10 | 369 | 0 | 133 | Yes |
| 3 | 62.70 | 43 | 10 | 43 | 1218 | 0 | 207 | Yes |
| 4 | 278.70 | 230 | 43 | 230 | 5189 | 0 | 271 | Yes |

Evaluated includes the empty plan and all other prefixes. Expanded counts
nodes that enter the candidate loop, even when every action is rejected.
