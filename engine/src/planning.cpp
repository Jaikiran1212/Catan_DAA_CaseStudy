#include "catan/planning.hpp"
#include <algorithm>
#include <tuple>

namespace catanlan {
namespace {
bool touchesOwnRoad(const GameState& s, int p, int v) {
    for (int e : s.board.vertexEdges[v])
        if (s.edgeOwner[e] == p) return true;
    return false;
}
bool farEnough(const GameState& s, int v) {
    if (s.vertexOwner[v] != kNone) return false;
    for (int e : s.board.vertexEdges[v])
        if (s.vertexOwner[s.board.otherEnd(e, v)] != kNone) return false;
    return true;
}
std::vector<int> cost(ActionType t) {
    if (t == ActionType::Road) return {Brick, Lumber};
    return {Brick, Lumber, Wool, Grain};
}
}

const std::vector<Action>& candidates() {
    static const std::vector<Action> all = [] {
        std::vector<Action> a;
        for (int v = 0; v < kVertices; ++v) a.push_back({ActionType::Settlement, v});
        for (int e = 0; e < kEdges; ++e) a.push_back({ActionType::Road, e});
        return a;
    }();
    return all;
}

bool isOpenSite(const GameState& s, int p, int v) {
    return farEnough(s, v) && touchesOwnRoad(s, p, v);
}

bool isLegal(const GameState& s, int p, const Action& a) {
    if (p < 0 || p >= kPlayers || a.id < 0) return false;
    for (int r : cost(a.type))
        if (s.hands[p][r] < 1) return false;
    if (a.type == ActionType::Settlement) {
        if (a.id >= kVertices || !isOpenSite(s, p, a.id)) return false;
        int built = 0;
        for (int v = 0; v < kVertices; ++v)
            if (s.vertexOwner[v] == p && s.vertexLevel[v] == 1) ++built;
        return built < kMaxSettlements;
    }
    if (a.id >= kEdges || s.edgeOwner[a.id] != kNone) return false;
    if (std::count(s.edgeOwner.begin(), s.edgeOwner.end(), p) >= kMaxRoads) return false;
    for (int v : s.board.edges[a.id]) {
        if (s.vertexOwner[v] == p) return true;
        // An opponent's building blocks a road from continuing through it.
        if (s.vertexOwner[v] == kNone && touchesOwnRoad(s, p, v)) return true;
    }
    return false;
}

bool applyAction(GameState& s, int p, const Action& a) {
    if (!isLegal(s, p, a)) return false;
    for (int r : cost(a.type)) --s.hands[p][r];
    if (a.type == ActionType::Road) s.edgeOwner[a.id] = p;
    else { s.vertexOwner[a.id] = p; s.vertexLevel[a.id] = 1; }
    return true;
}

// score = wBuild * sum(5 + pips) of new settlements
//       + wSite  * sum(5 + pips) of newly opened sites - number of actions
int scorePlan(const PlanRequest& req, const std::vector<Action>& plan, const GameState& end) {
    bool build = req.preference == Preference::Settlement;
    int wBuild = build ? 10 : 2, wSite = build ? 1 : 5;
    int score = -static_cast<int>(plan.size());
    for (const Action& a : plan)
        if (a.type == ActionType::Settlement) score += wBuild * (5 + end.board.pips(a.id));
    for (int v = 0; v < kVertices; ++v)
        if (isOpenSite(end, req.player, v) && !isOpenSite(req.state, req.player, v))
            score += wSite * (5 + end.board.pips(v));
    return score;
}

// Higher score, then shorter plan, then smaller (type, id) sequence.
bool isBetter(int score, const std::vector<Action>& plan, const PlanResult& best) {
    if (score != best.score) return score > best.score;
    if (plan.size() != best.plan.size()) return plan.size() < best.plan.size();
    return std::lexicographical_compare(
        plan.begin(), plan.end(), best.plan.begin(), best.plan.end(),
        [](const Action& x, const Action& y) {
            return std::tie(x.type, x.id) < std::tie(y.type, y.id);
        });
}
}
