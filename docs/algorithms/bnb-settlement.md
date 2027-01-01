# Branch and Bound settlement planning

Member 3 · feature/bnb-settlement

Call `catanlan::planBnBSettlement(request)`. The planner sets the settlement
preference internally. As in the exhaustive planner, the first action is the
recommendation, and an empty plan means stop. Invalid players return an empty
result without searching. Nonpositive horizons evaluate only the empty plan.

## Search

Visit each legal prefix in shared candidate order, including the empty plan.
Score it before pruning because stopping is always allowed. Keep the best
score and path seen so far (the incumbent), using the shared shorter-plan and
lexicographic tie rules. Each applyAction validates the build and pays for it.
After recursion restore the player's hand and the previously empty slot.

## Why the upper bound is safe

A site's value is 5 + pips. Let M be the largest value anywhere on the board,
O the number of currently open sites, and A the largest value among them
(zero if none). Let S be the current score. The shared settlement score pays
10 times the value for each settlement built and once the value for each
new site still open, minus one point per action.

Every remaining action costs one brick and one lumber. Set D to the minimum
of the remaining horizon and both resource counts. For each possible number
of roads r from zero to the smaller of D and the remaining road pieces, use

    b = min(D - r, wool, grain, settlement pieces left, O + r)
    f = min(b, r)
    U(r) = S + 10 × (f × M + (b - f) × A) + r × M - r - b

A legal road starts at an owned building or a vertex already touching an
owned road. That endpoint is either occupied, already open, or too close to
a building. Therefore only the other endpoint can become newly open. No
action removes a building, and placing a settlement cannot open sites.
At most r builds can use sites opened by these roads. Give those the global
maximum M and all other builds the best current value A. Using the largest
possible b is optimistic because each additional feasible build increases
this estimated reward by more than its one-point cost.

The estimate retains all existing site bonuses and awards up to r more,
even if a settlement consumes or blocks them. Ignoring those losses can
only increase the estimate. Thus the maximum of S and all U(r) bounds every
continuation. Prune below the incumbent. At equality prune only when the
current prefix is already at least as long as the incumbent, since every
descendant would be longer. This preserves both tie rules.

## Tests and comparison

The test executable checks 153 cases against exhaustive search, including
24 seeds across six horizons. It checks exact moves, score, legal replay,
resource and piece shortages, occupied and adjacent vertices, connectivity,
a synthetic equal-value tie, state preservation and counter identities.
A separate invalid-player check verifies that search never starts.

The benchmark reproduces Jaikiran's fixture from
`benchmarks/backtracking/benchmark_settlement.cpp`. Both functions receive
the same makeGame(17) snapshot with player 1, edge 0, a settlement at its
first endpoint, hand {4,4,2,2,0} and Settlement preference. Both use the
same candidates, scoring, constraints and ordering. After one warm-up per
planner and depth, alternate which planner runs first for 21 pairs. Report
median internal steady-clock time, including setup of the search state and
excluding replay. Every timed plan matched the exhaustive warm-up exactly
and passed replay and rescoring.

| Depth | Planner | Median µs | Visited | Expanded | Evaluated | Rejected | Bound pruned | Score | Legal |
|---:|---|---:|---:|---:|---:|---:|---:|---:|:---|
| 2 | Backtracking | 26.60 | 10 | 3 | 10 | 369 | 0 | 108 | Yes |
| 2 | B&B | 27.70 | 10 | 3 | 10 | 369 | 0 | 108 | Yes |
| 3 | Backtracking | 62.20 | 43 | 10 | 43 | 1218 | 0 | 167 | Yes |
| 3 | B&B | 47.80 | 30 | 7 | 30 | 853 | 3 | 167 | Yes |
| 4 | Backtracking | 257.90 | 230 | 43 | 230 | 5189 | 0 | 177 | Yes |
| 4 | B&B | 164.60 | 139 | 25 | 139 | 3012 | 18 | 177 | Yes |

Visited and evaluated include all stopping points reached. Expanded counts
candidate loops. Rejected counts failed applications only. Bound pruned
counts roots of skipped continuations. At depth 2 the bound added overhead
without pruning. The deeper results are specific to this fixture and machine.

## Complexity

With maximum legal branching factor b and effective depth d, at most
1 + b + ... + b^d nodes are visited. The fixed board has 126 candidates,
54 vertices and at most 15 road counts above zero to consider per bound.
For N visited nodes, time is O(N × (126 + d)) including path scoring and
comparison. The worst case remains exponential. The stack and paths use
O(d) space beyond fixed board copies.

## Reproduce on Windows

Run from this checkout in an x64 Visual Studio 2022 Developer Command
Prompt. Compile the backtracking file separately to avoid two object files
with the same name. Shared CMake does not register these targets yet.

```bat
if not exist build mkdir build
cd build
cl /nologo /O2 /EHsc /std:c++17 /I../engine/include /c /Fo:baseline.obj ../algorithms/backtracking/settlement_planner.cpp
cl /nologo /O2 /EHsc /std:c++17 /I../engine/include /Fe:compare.exe ../engine/src/board.cpp ../engine/src/planning.cpp ../algorithms/branch_and_bound/settlement_planner.cpp ../benchmarks/branch_and_bound/benchmark_settlement.cpp baseline.obj
cl /nologo /O2 /EHsc /std:c++17 /I../engine/include /Fe:check.exe ../tests/branch_and_bound/test_settlement_planner.cpp board.obj planning.obj baseline.obj settlement_planner.obj
check.exe
compare.exe
cd ..
```
