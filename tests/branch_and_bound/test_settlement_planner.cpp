#include "../../algorithms/backtracking/settlement_planner.hpp"
#include "../../algorithms/branch_and_bound/settlement_planner.hpp"
#include <cstdio>
#include <cstdlib>

using namespace catanlan;
#define CHECK(x) do { if (!(x)) { std::fprintf(stderr, "line %d: %s\n", __LINE__, #x); std::exit(1); } } while (0)

namespace {
int cases = 0;

PlanResult compare(PlanRequest req) {
    ++cases;
    const auto expected = planBacktrackingSettlement(req);
    auto replay = req.state;
    const auto got = planBnBSettlement(req);
    CHECK(req.state.hands == replay.hands && req.state.edgeOwner == replay.edgeOwner);
    CHECK(req.state.vertexOwner == replay.vertexOwner && req.state.vertexLevel == replay.vertexLevel);
    CHECK(got.score == expected.score && got.plan.size() == expected.plan.size());
    for (std::size_t i = 0; i < got.plan.size(); ++i) {
        Action a = got.plan[i];
        CHECK(a.type == expected.plan[i].type && a.id == expected.plan[i].id);
        CHECK(applyAction(replay, req.player, a));
    }
    req.preference = Preference::Settlement;
    CHECK(scorePlan(req, got.plan, replay) == got.score);
    const auto& s = got.stats;
    CHECK(s.visited == s.evaluated && s.visited <= expected.stats.visited);
    CHECK(s.expanded + s.boundPruned <= s.visited);
    CHECK(s.expanded * static_cast<long long>(candidates().size()) == s.rejected + s.visited - 1);
    return got;
}
}

int main() {
    PlanRequest req{makeGame(17), 1, Preference::Settlement, 4};
    auto& s = req.state;
    s.hands[1] = {4, 4, 2, 2, 0};
    CHECK(compare(req).plan.empty()); // no network
    const auto [u, v] = s.board.edges[0];
    s.edgeOwner[0] = 1;
    s.vertexOwner[u] = 1;
    s.vertexLevel[u] = 1;
    CHECK(!isLegal(s, 1, {ActionType::Settlement, u})); // occupied
    CHECK(!isLegal(s, 1, {ActionType::Settlement, v})); // distance
    auto result = compare(req);
    CHECK(result.stats.boundPruned > 0 && result.stats.rejected > 0);
    CHECK(result.stats.visited < planBacktrackingSettlement(req).stats.visited);
    req.horizon = 2;
    result = compare(req);
    CHECK(result.plan.size() == 2 && result.plan[0].type == ActionType::Road);
    CHECK(result.plan[1].type == ActionType::Settlement);

    s.vertexOwner[u] = kNone;
    s.vertexLevel[u] = 0;
    req.horizon = 1;
    for (auto resource : {Brick, Lumber, Wool, Grain}) {
        const Hand before = s.hands[1];
        s.hands[1][resource] = 0;
        auto restricted = compare(req);
        for (auto a : restricted.plan) CHECK(a.type != ActionType::Settlement);
        if (resource == Brick || resource == Lumber) {
            CHECK(restricted.stats.boundPruned == 1 && restricted.stats.rejected == 0);
        }
        s.hands[1] = before;
    }
    // Equal rewards at the two connected endpoints force the ID tie-break.
    for (auto& h : s.board.hexes) h.number = 0;
    result = compare(req);
    CHECK(result.plan.size() == 1 && result.plan[0].type == ActionType::Settlement);
    CHECK(result.plan[0].id == (u < v ? u : v));

    int used = 0;
    for (int i = kVertices - 1; i >= 0 && used < kMaxSettlements; --i) {
        bool free = i != u && i != v;
        for (int e : s.board.vertexEdges[i]) {
            int j = s.board.otherEnd(e, i);
            if (j == u || j == v || s.vertexOwner[j] != kNone) free = false;
        }
        if (free) {
            s.vertexOwner[i] = 1;
            s.vertexLevel[i] = 1;
            ++used;
        }
    }
    CHECK(used == kMaxSettlements && isOpenSite(s, 1, u));
    CHECK(!isLegal(s, 1, {ActionType::Settlement, u}));
    result = compare(req);
    for (auto a : result.plan) CHECK(a.type == ActionType::Road);

    for (int seed = 0; seed < 24; ++seed) {
        const int p = seed % kPlayers;
        PlanRequest sample{makeGame(seed), p, Preference::Expansion, 4};
        auto& board = sample.state;
        board.hands[p] = {4, 4, 2, 2, 0};
        int edge = (seed * 7) % kEdges;
        board.edgeOwner[edge] = p;
        if (seed % 3 != 0) {
            int start = board.board.edges[edge][0];
            board.vertexOwner[start] = seed % 3 == 1 ? p : (p + 1) % kPlayers;
            board.vertexLevel[start] = 1;
        }
        for (int depth : {-1, 0, 1, 2, 3, 4}) {
            sample.horizon = depth;
            auto checked = compare(sample);
            if (depth <= 0) CHECK(checked.plan.empty() && checked.stats.expanded == 0);
        }
    }
    req.player = kPlayers;
    CHECK(planBnBSettlement(req).stats.visited == 0);
    std::printf("Passed %d comparisons with exhaustive search\n", cases);
}
