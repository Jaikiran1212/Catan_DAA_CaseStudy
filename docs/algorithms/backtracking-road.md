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
| 2 | 23.20 | 10 | 3 | 10 | 369 | 0 | 133 | Yes |
| 3 | 67.70 | 43 | 10 | 43 | 1218 | 0 | 207 | Yes |
| 4 | 299.50 | 230 | 43 | 230 | 5189 | 0 | 271 | Yes |

Evaluated includes the empty plan and all other prefixes. Expanded counts
nodes that enter the candidate loop, even when every action is rejected.


## Review 1 — interpreting the benchmark

The depth-4 run visited 230 states, about 5.35 times the 43 at depth 3.
Its median runtime increased about 4.42 times. The best score rose from
207 to 271. These ratios describe this fixture and machine. They do not
predict runtime on other boards.

At depth 4, each of 43 expanded states checks 54 vertices and 72 edges.
That gives 5,418 attempts. Subtracting 5,189 illegal moves leaves 229
successful builds. Adding the root explains all 230 visits. Each successful
build has a matching undo. A rejected move never changes the board.

## Exporting a road search

From the repository root, in an x64 Visual Studio Developer Command Prompt, run

```bat
cl /nologo /O2 /std:c++17 /EHsc /Iengine/include benchmarks/backtracking/benchmark_road.cpp algorithms/backtracking/road_planner.cpp engine/src/board.cpp engine/src/planning.cpp /Fe:benchmark_road.exe
benchmark_road.exe
benchmark_road.exe --trace 2 > road-trace.csv
cl /nologo /O2 /std:c++17 /EHsc /Iengine/include tests/backtracking/test_road_planner.cpp algorithms/backtracking/road_planner.cpp engine/src/board.cpp engine/src/planning.cpp /Fe:test_road.exe
test_road.exe
```

The optional trace accepts a depth from 0 through 4. The normal benchmark
runs without an observer. CSV output and callback time are excluded from
the timings above. The existing planner function still fits PlannerFn.

- `visit` shows the current path's score before comparison. An `improve`
  row records a new incumbent, including a winning tie-break.
- `reject` identifies an illegal candidate at the current depth.
- `limit` marks the horizon. A `dead_end` has depth remaining but no legal moves.
- `undo` identifies the removed move. The depth, hand and score already
  describe the restored parent. The best score persists.
- Road endpoints are vertex IDs. A value of −1 indicates an inapplicable field.

For a short demonstration, filter out reject rows and retain the original
step numbers. In the depth-2 trace, steps 114–117 show road 2 connecting
vertices 1 and 4. Brick and lumber each fall from 3 to 2. The score reaches
43. Undo restores both counts to 3 and the parent score to −1, while the
best stays 43. Step 121 tries road 6 from that same parent and scores 63.

The restoration test rebuilds the active path from the original board on
every event and compares all hands, road owners, building owners and levels.
A second case gives the player just one brick and one lumber. Sibling
branches must reuse that pair. The test also checks the traced result against
the ordinary planner and the independent copy-per-child search.
