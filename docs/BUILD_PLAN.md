# Build plan

## Structure (* = exists now)
    engine/include/catan/  *state.hpp *planning.hpp
    engine/src/            *board.cpp *planning.cpp, later game rules, main.cpp
    algorithms/{backtracking,branch_and_bound}/{settlement,road}_planner.{hpp,cpp}
    tests/{common*,backtracking,branch_and_bound}/
    benchmarks/{backtracking,branch_and_bound}/
    server/  web/  docs/algorithms/

## Engine interface (decision)
Node starts one C++ engine process and exchanges one JSON object per line over
stdin/stdout. Chosen over a native addon: no node-gyp setup on four laptops.
The server holds the sockets; the engine holds the rules.

## Contract for each planner
- Signature: catanlan::PlanResult planX(const catanlan::PlanRequest&)
- Try candidates() in order; count a failed isLegal as `rejected`.
- Every node, including the empty plan, is a valid plan: score it with
  scorePlan and keep it if isBetter. Start with best.score = 0, empty plan.
- Settlement and road modules differ by `preference`; both may build roads
  and settlements.
- Branch and Bound owners must prove their own upper bound.

## Phases
1. Shared core (done)  2. Four planners  3. Full rules and engine
4. LAN server  5. Web UI  6. Four-laptop testing

## Branches and owners
feature/backtracking-settlement  Jaikiran
feature/backtracking-road        Sivaadhithian
feature/bnb-settlement           Jayanthh
feature/bnb-road                 Kavin
Shared files change only through a Pull Request reviewed by another member.
