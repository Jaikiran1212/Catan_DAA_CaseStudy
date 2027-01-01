#include "../../algorithms/backtracking/settlement_planner.hpp"
#include "../../algorithms/branch_and_bound/settlement_planner.hpp"
#include <algorithm>
#include <cstdio>
#include <cstdlib>

using namespace catanlan;

namespace {
// Match benchmarks/backtracking/benchmark_settlement.cpp exactly.
PlanRequest fixture(int depth) {
    PlanRequest req{makeGame(17), 1, Preference::Settlement, depth};
    auto& s = req.state;
    const int start = s.board.edges[0][0];
    s.vertexOwner[start] = 1;
    s.vertexLevel[start] = 1;
    s.edgeOwner[0] = 1;
    s.hands[1] = {4, 4, 2, 2, 0};
    return req;
}

void validate(const PlanRequest& req, const PlanResult& expected, const PlanResult& result) {
    auto state = req.state;
    bool ok = result.score == expected.score && result.plan.size() == expected.plan.size()
        && result.plan.size() <= static_cast<std::size_t>(req.horizon);
    for (std::size_t j = 0; ok && j < result.plan.size(); ++j) {
        const Action a = result.plan[j];
        ok = a.id == expected.plan[j].id && a.type == expected.plan[j].type
            && applyAction(state, req.player, a);
    }
    if (!ok || scorePlan(req, result.plan, state) != result.score) {
        std::fprintf(stderr, "Illegal or differing result at depth %d\n", req.horizon);
        std::exit(1);
    }
}

void report(const char* name, int depth, const PlanResult& result, std::vector<double> times) {
    std::sort(times.begin(), times.end());
    const auto& s = result.stats;
    std::printf("%s,%d,%.2f,%lld,%lld,%lld,%lld,%lld,%d,yes\n", name, depth,
        times[times.size()/2], s.visited, s.expanded, s.evaluated, s.rejected,
        s.boundPruned, result.score);
}
}

int main() {
    std::puts("planner,depth,median_us,visited,expanded,evaluated,rejected,pruned,score,legal");
    for (int depth : {2, 3, 4}) {
        const auto req = fixture(depth);
        const auto baseline = planBacktrackingSettlement(req);
        const auto bounded = planBnBSettlement(req);
        validate(req, baseline, bounded);
        std::vector<double> times[2];
        const PlannerFn planners[] = {planBacktrackingSettlement, planBnBSettlement};
        for (int i = 0; i < 21; ++i) {
            for (int j = 0; j < 2; ++j) {
                const int index = (i + j) % 2;
                const auto result = planners[index](req);
                validate(req, baseline, result);
                times[index].push_back(result.micros);
            }
        }
        report("backtracking", depth, baseline, times[0]);
        report("bnb", depth, bounded, times[1]);
    }
}
