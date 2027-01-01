#include "../../algorithms/backtracking/road_planner.hpp"
#include <algorithm>
#include <cstdio>
#include <cstdlib>
#include <cstring>

using namespace catanlan;

// Reuse this input and runner with the other road PlannerFn.
PlanRequest fixture(int depth) {
    PlanRequest req{makeGame(29), 2, Preference::Expansion, depth};
    auto& s = req.state;
    const int start = s.board.edges[0][0];
    s.vertexOwner[start] = req.player;
    s.vertexLevel[start] = 1;
    s.edgeOwner[0] = req.player;
    s.hands[req.player] = {4, 4, 2, 2, 0};
    return req;
}

void run(PlannerFn planner, const PlanRequest& req) {
    const auto warm = planner(req);
    std::vector<double> times;
    for (int i = 0; i < 21; ++i) {
        auto result = planner(req);
        times.push_back(result.micros);
        auto end = req.state;
        bool valid = result.plan.size() <= static_cast<std::size_t>(req.horizon)
            && result.plan.size() == warm.plan.size() && result.score == warm.score;
        for (std::size_t j = 0; valid && j < result.plan.size(); ++j) {
            auto a = result.plan[j];
            valid = a.type == warm.plan[j].type && a.id == warm.plan[j].id
                && applyAction(end, req.player, a);
        }
        if (!valid || scorePlan(req, result.plan, end) != result.score) {
            std::fprintf(stderr, "Invalid or inconsistent plan at depth %d\n", req.horizon);
            std::exit(1);
        }
    }
    std::sort(times.begin(), times.end());
    const auto& s = warm.stats;
    std::printf("%d,%.2f,%lld,%lld,%lld,%lld,%lld,%d,yes\n", req.horizon,
        times[times.size()/2], s.visited, s.expanded, s.evaluated, s.rejected,
        s.boundPruned, warm.score);
}

// Export separately so CSV formatting never enters the benchmark samples.
void trace(int depth) {
    const auto req = fixture(depth);
    long long step = 0;
    std::puts("step,event,depth,move,id,v1,v2,brick,lumber,wool,grain,ore,score,best");
    traceBacktrackingRoad(req, [&](const RoadStep& row) {
        const char* names[] = {"visit", "improve", "reject", "limit", "dead_end", "undo"};
        const Action* a = row.action;
        if (!a && !row.path.empty()) a = &row.path.back();
        const bool road = a && a->type == ActionType::Road;
        const auto& h = row.state.hands[req.player];
        std::printf("%lld,%s,%zu,%s,%d,%d,%d,%d,%d,%d,%d,%d,%d,%d\n",
            ++step, names[static_cast<int>(row.event)], row.path.size(),
            road ? "road" : a ? "settlement" : "root", a ? a->id : -1,
            road ? req.state.board.edges[a->id][0] : -1,
            road ? req.state.board.edges[a->id][1] : -1,
            h[Brick], h[Lumber], h[Wool], h[Grain], h[Ore], row.score, row.bestScore);
    });
}

int main(int argc, char** argv) {
    if (argc == 3 && std::strcmp(argv[1], "--trace") == 0 &&
        std::strlen(argv[2]) == 1 && argv[2][0] >= '0' && argv[2][0] <= '4') {
        trace(argv[2][0] - '0');
        return 0;
    }
    if (argc != 1) {
        std::fprintf(stderr, "Usage: benchmark_road [--trace 0..4]\n");
        return 2;
    }
    std::puts("depth,median_us,visited,expanded,evaluated,rejected,pruned,score,legal");
    for (int depth : {2, 3, 4}) run(planBacktrackingRoad, fixture(depth));
}
