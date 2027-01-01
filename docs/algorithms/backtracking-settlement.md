# Backtracking settlement planner

Jaikiran · feature/backtracking-settlement · requires shared core 1f3aa83

Call `catanlan::planBacktrackingSettlement(request)` on a valid game snapshot.
The first action is the recommendation. An empty plan means stop. Invalid player
indices return an empty result without searching. Nonpositive horizons score only
the root. Use small horizons for interactive work.

## Search and correctness

The solver fixes the preference to Settlement. It tries all 54 vertex IDs then
72 edge IDs in shared order. Roads can enable later settlements. The shared
applyAction checks occupancy, distance, road access, piece limits and payment
before changing anything. After each child, the solver restores the hand,
clears the newly occupied slot and removes the last action. The board is
unchanged. Siblings therefore start from the same state.

Each prefix is a complete option because stopping is allowed. The score is
10 times the sum of (5 + pips) for new settlements, plus the sum of (5 + pips)
for newly open sites still available at the end, minus the action count.
Ties favor fewer actions, then lexicographic action type and ID. Since the search
tries every legal continuation up to the horizon and compares every prefix
with isBetter, it returns the best reachable plan under that objective.

For branching factor at most b and depth d, the number of visited prefixes N
is at most 1 + b + ... + b^d. On the fixed board, each expansion checks 126
candidates and scoring or copying a path costs O(1 + d). Time is O(N(126 + d)).
Auxiliary space is O(d) beyond fixed board copies, including the recursion stack,
current path and best plan. There is no bound pruning.

## Reproduce from the repository root

Use an x64 Visual Studio 2022 Developer Command Prompt. The shared CMake
configuration currently registers only the core test.

```bat
if not exist build mkdir build
cd build
cl /nologo /O2 /EHsc /std:c++17 /I../engine/include /Fe:check.exe ../engine/src/board.cpp ../engine/src/planning.cpp ../algorithms/backtracking/settlement_planner.cpp ../tests/backtracking/test_settlement_planner.cpp
check.exe
cl /nologo /O2 /EHsc /std:c++17 /I../engine/include /Fe:measure.exe ../benchmarks/backtracking/benchmark_settlement.cpp board.obj planning.obj settlement_planner.obj
measure.exe
cd ..
```

Tests compare the exact sequence and score with a copy-per-child traversal
using the same shared rules. They cover occupied and adjacent intersections,
missing connections, resource and piece exhaustion, no moves, depth limits,
road-enabled builds, input preservation, replay and counter consistency.

## Measurements

MSVC 19.44.35227 x64, /O2, one warm-up then median of 21 steady-clock
measurements per depth. Timing includes snapshot copies and search, excludes
fixture preparation, replay and printing. Each run must match the warm-up
sequence and score and pass legal replay and rescoring.

| Depth | Median µs | Visited | Expanded | Evaluated | Rejected | Bound pruned | Score | Legal |
|---:|---:|---:|---:|---:|---:|---:|---:|:---|
| 2 | 21.40 | 10 | 3 | 10 | 369 | 0 | 108 | Yes |
| 3 | 63.60 | 43 | 10 | 43 | 1218 | 0 | 167 | Yes |
| 4 | 291.30 | 230 | 43 | 230 | 5189 | 0 | 177 | Yes |

Visited and evaluated include the empty plan. Expanded counts nodes where the
candidate loop runs. Rejected counts failed applications, including failures
from insufficient resources.

For comparison with Jayanthh, reuse fixture(depth) and run in
`benchmarks/backtracking/benchmark_settlement.cpp` with both planner functions
on the same machine. The proposed fixture uses makeGame(17), player 1, edge 0,
a settlement at its first endpoint, hand {4,4,2,2,0} and Settlement preference.
Keep shared ordering, scoring, legality and tie-breaking identical. Verify equal
scores and plans before comparing times. No paired results are available yet.
