#include "../../algorithms/backtracking/road_planner.hpp"
#include <cstdio>
#include <cstdlib>

using namespace catanlan;
#define CHECK(x) do { if (!(x)) { std::fprintf(stderr, "line %d: %s\n", __LINE__, #x); std::exit(1); } } while (0)

// Compare with a copy-per-child traversal that never needs to undo a move.
void reference(const PlanRequest& req, const GameState& state,
               std::vector<Action> path, PlanResult& best) {
    ++best.stats.visited;
    int value = scorePlan(req, path, state);
    if (isBetter(value, path, best)) {
        best.score = value;
        best.plan = path;
    }
    if (static_cast<int>(path.size()) >= req.horizon) return;
    ++best.stats.expanded;
    for (Action a : candidates()) {
        if (!isLegal(state, req.player, a)) {
            ++best.stats.rejected;
            continue;
        }
        auto child = state;
        CHECK(applyAction(child, req.player, a));
        auto moves = path;
        moves.push_back(a);
        reference(req, child, moves, best);
    }
}

PlanResult verify(PlanRequest req) {
    auto replay = req.state;
    auto got = planBacktrackingRoad(req);
    CHECK(req.state.hands == replay.hands && req.state.edgeOwner == replay.edgeOwner);
    CHECK(req.state.vertexOwner == replay.vertexOwner && req.state.vertexLevel == replay.vertexLevel);
    req.preference = Preference::Expansion;
    PlanResult expected;
    reference(req, req.state, {}, expected);
    CHECK(got.score == expected.score && got.plan.size() == expected.plan.size());
    CHECK(got.stats.visited == expected.stats.visited && got.stats.evaluated == got.stats.visited);
    CHECK(got.stats.expanded == expected.stats.expanded && got.stats.boundPruned == 0);
    CHECK(got.stats.rejected == expected.stats.rejected);
    for (std::size_t i = 0; i < got.plan.size(); ++i) {
        Action a = got.plan[i];
        CHECK(a.type == expected.plan[i].type && a.id == expected.plan[i].id);
        CHECK(applyAction(replay, req.player, a));
    }
    CHECK(scorePlan(req, got.plan, replay) == got.score);
    return got;
}

// Reconstruct every reported state independently, including inside the
// recursion. Checking the original request alone misses sibling leakage.
void checkTrace(PlanRequest req, bool expectMixed) {
    req.preference = Preference::Expansion;
    long long visits = 0, rejected = 0, roads = 0, settlements = 0, leaves = 0;
    std::vector<Action> stack;
    int best = 0;
    auto got = traceBacktrackingRoad(req, [&](const RoadStep& step) {
        if (step.event == RoadEvent::Visit) {
            ++visits;
            if (!step.path.empty()) stack.push_back(step.path.back());
        } else if (step.event == RoadEvent::Undo) {
            CHECK(step.action && !stack.empty());
            CHECK(stack.back().type == step.action->type && stack.back().id == step.action->id);
            if (step.action->type == ActionType::Road) ++roads;
            else ++settlements;
            stack.pop_back();
        } else if (step.event == RoadEvent::Reject) {
            CHECK(step.action && !isLegal(step.state, req.player, *step.action));
            ++rejected;
        } else if (step.event == RoadEvent::DeadEnd) {
            ++leaves;
        }
        CHECK(stack.size() == step.path.size());
        auto expected = req.state;
        for (std::size_t i = 0; i < stack.size(); ++i) {
            CHECK(stack[i].id == step.path[i].id && stack[i].type == step.path[i].type);
            CHECK(applyAction(expected, req.player, stack[i]));
        }
        CHECK(expected.hands == step.state.hands);
        CHECK(expected.edgeOwner == step.state.edgeOwner);
        CHECK(expected.vertexOwner == step.state.vertexOwner);
        CHECK(expected.vertexLevel == step.state.vertexLevel);
        CHECK(scorePlan(req, stack, expected) == step.score);
        CHECK(step.bestScore >= best);
        best = step.bestScore;
    });
    CHECK(stack.empty() && visits == got.stats.visited && rejected == got.stats.rejected);
    CHECK(roads + settlements == visits - 1 && best == got.score);
    if (expectMixed) CHECK(roads > 0 && settlements > 0);
    else CHECK(leaves > 0);
    const auto normal = verify(req);
    CHECK(normal.score == got.score && normal.plan.size() == got.plan.size());
    CHECK(normal.stats.visited == visits && normal.stats.rejected == rejected);
    for (std::size_t i = 0; i < got.plan.size(); ++i) {
        CHECK(normal.plan[i].type == got.plan[i].type && normal.plan[i].id == got.plan[i].id);
    }
}

int main() {
    constexpr int p = 2;
    PlanRequest req{makeGame(29), p, Preference::Settlement, 2};
    auto& s = req.state;
    s.hands[p] = {3, 3, 0, 0, 0};
    CHECK(verify(req).stats.visited == 1); // disconnected
    const auto [u, v] = s.board.edges[0];
    s.vertexOwner[u] = p;
    s.vertexLevel[u] = 1;
    for (int depth : {-1, 0, 1, 2}) {
        req.horizon = depth;
        auto result = verify(req);
        if (depth <= 0) CHECK(result.stats.expanded == 0);
        if (depth == 1) CHECK(result.stats.visited > 1 && result.plan.empty());
        if (depth == 2) CHECK(result.plan.size() == 2 && result.score > 0);
    }

    s.edgeOwner[0] = p;
    CHECK(!isLegal(s, p, {ActionType::Road, 0}));
    int extension = -1;
    for (int e : s.board.vertexEdges[v]) if (e != 0) extension = e;
    CHECK(extension >= 0 && isLegal(s, p, {ActionType::Road, extension}));
    const auto open = s;
    s.edgeOwner[extension] = 1;
    CHECK(!isLegal(s, p, {ActionType::Road, extension}));
    verify(req);
    s = open;
    s.vertexOwner[u] = kNone;
    s.vertexLevel[u] = 0;
    s.vertexOwner[v] = 1;
    s.vertexLevel[v] = 1;
    CHECK(!isLegal(s, p, {ActionType::Road, extension}));
    verify(req);
    for (auto resource : {Brick, Lumber}) {
        s = open;
        s.hands[p][resource] = 0;
        CHECK(verify(req).stats.visited == 1);
    }

    s = open;
    for (int i = 1; i < kMaxRoads; ++i) {
        bool built = false;
        for (int e = 0; e < kEdges; ++e) {
            s.hands[p] = {2, 2, 0, 0, 0};
            if (applyAction(s, p, {ActionType::Road, e})) {
                built = true;
                break;
            }
        }
        CHECK(built);
    }
    CHECK(verify(req).stats.visited == 1); // pieces exhausted, resources remain
    s = open;
    s.hands[p] = {3, 3, 2, 2, 0};
    req.horizon = 3;
    s.hands[p][Ore] = 2; // untouched even while paying for settlements
    s.hands[1] = {1, 2, 3, 4, 5};
    checkTrace(req, true);
    s.hands[p] = {1, 1, 0, 0, 2}; // every sibling must reuse the last pair
    checkTrace(req, false);
    CHECK(verify(req).stats.visited > 2);
    s.hands[p][Brick] = 0;
    checkTrace(req, false);
    req.player = -1;
    CHECK(planBacktrackingRoad(req).plan.empty());
    std::puts("Road planner checks passed");
}
