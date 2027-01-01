#include "../../algorithms/backtracking/settlement_planner.hpp"
#include <cstdio>
#include <cstdlib>

using namespace catanlan;
#define CHECK(x) do { if (!(x)) { std::fprintf(stderr, "line %d: %s\n", __LINE__, #x); std::exit(1); } } while (0)

// Independent traversal copies each child, so it does not rely on undo logic.
void oracle(PlanRequest const& req, GameState const& state,
            std::vector<Action> path, PlanResult& best) {
    int score = scorePlan(req, path, state);
    if (isBetter(score, path, best)) {
        best.score = score;
        best.plan = path;
    }
    if (static_cast<int>(path.size()) >= req.horizon) return;
    for (auto a : candidates()) {
        if (!isLegal(state, req.player, a)) continue;
        auto next = state;
        CHECK(applyAction(next, req.player, a));
        auto child = path;
        child.push_back(a);
        oracle(req, next, child, best);
    }
}

PlanResult verify(PlanRequest const& req) {
    auto state = req.state;
    auto result = planBacktrackingSettlement(req);
    CHECK(req.state.hands == state.hands && req.state.edgeOwner == state.edgeOwner);
    CHECK(req.state.vertexOwner == state.vertexOwner && req.state.vertexLevel == state.vertexLevel);
    PlanResult expected;
    oracle(req, state, {}, expected);
    CHECK(result.score == expected.score && result.plan.size() == expected.plan.size());
    for (std::size_t i = 0; i < result.plan.size(); ++i) {
        auto a = result.plan[i];
        CHECK(a.type == expected.plan[i].type && a.id == expected.plan[i].id);
        CHECK(applyAction(state, req.player, a));
    }
    CHECK(scorePlan(req, result.plan, state) == result.score);
    const auto& s = result.stats;
    CHECK(s.evaluated == s.visited && s.boundPruned == 0);
    CHECK(s.expanded * static_cast<long long>(candidates().size()) == s.rejected + s.visited - 1);
    return result;
}

int main() {
    PlanRequest r{makeGame(17), 1, Preference::Settlement, 1};
    auto& s = r.state;
    s.hands[1] = {3, 3, 2, 2, 0};
    CHECK(verify(r).plan.empty()); // no network
    s.edgeOwner[0] = 1;
    const auto [u, v] = s.board.edges[0];
    CHECK(verify(r).plan.front().type == ActionType::Settlement);
    auto initial = s;
    s.vertexOwner[u] = 2;
    s.vertexLevel[u] = 1;
    CHECK(!isLegal(s, 1, {ActionType::Settlement, u}));
    CHECK(!isLegal(s, 1, {ActionType::Settlement, v}));
    for (auto a : verify(r).plan) CHECK(a.type == ActionType::Road);
    s = initial;
    s.hands[1][Wool] = 0;
    for (auto a : verify(r).plan) CHECK(a.type == ActionType::Road);
    s.hands[1][Brick] = 0;
    CHECK(verify(r).plan.empty());
    s = initial;
    int placed = 0;
    for (int i = kVertices - 1; i >= 0 && placed < kMaxSettlements; --i) {
        bool free = i != u && i != v;
        for (int e : s.board.vertexEdges[i]) {
            int j = s.board.otherEnd(e, i);
            if (j == u || j == v || s.vertexOwner[j] != kNone) free = false;
        }
        if (free) {
            s.vertexOwner[i] = 1;
            s.vertexLevel[i] = 1;
            ++placed;
        }
    }
    CHECK(placed == kMaxSettlements && isOpenSite(s, 1, u));
    for (auto a : verify(r).plan) CHECK(a.type == ActionType::Road);
    s = initial;
    s.vertexOwner[u] = 1;
    s.vertexLevel[u] = 1;
    for (int depth : {-1, 0, 1, 2, 3}) {
        r.horizon = depth;
        auto result = verify(r);
        if (depth <= 0) CHECK(result.plan.empty() && result.stats.expanded == 0);
        if (depth == 2) {
            CHECK(result.plan.size() == 2);
            CHECK(result.plan[0].type == ActionType::Road);
            CHECK(result.plan[1].type == ActionType::Settlement);
        }
    }
    r.player = kPlayers;
    CHECK(planBacktrackingSettlement(r).plan.empty());
    std::puts("Settlement checks passed");
}
