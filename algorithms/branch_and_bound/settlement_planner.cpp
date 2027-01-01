#include "settlement_planner.hpp"
#include <algorithm>
#include <chrono>

namespace catanlan {
namespace {
int upperBound(const GameState& s, int player, int depth, int score, int maxSite) {
    const auto& hand = s.hands[player];
    const int budget = std::min({depth, hand[Brick], hand[Lumber]});
    if (budget <= 0) return score;

    int pieces = kMaxSettlements;
    int open = 0, bestOpen = 0;
    for (int v = 0; v < kVertices; ++v) {
        if (s.vertexOwner[v] == player && s.vertexLevel[v] == 1) --pieces;
        if (isOpenSite(s, player, v)) {
            ++open;
            bestOpen = std::max(bestOpen, 5 + s.board.pips(v));
        }
    }
    const int builds = std::min({pieces, hand[Wool], hand[Grain]});
    const int roads = kMaxRoads - static_cast<int>(
        std::count(s.edgeOwner.begin(), s.edgeOwner.end(), player));

    // Each legal road has a connected endpoint, hence at most one fresh site.
    // Overpay new sites even if later occupied. Ignore lost site bonuses.
    int bound = score;
    for (int r = 0; r <= std::min(roads, budget); ++r) {
        const int b = std::min({builds, budget - r, open + r});
        const int fresh = std::min(b, r);
        const int reward = 10 * (fresh * maxSite + (b - fresh) * bestOpen);
        bound = std::max(bound, score + reward + r * maxSite - r - b);
    }
    return bound;
}

void visit(const PlanRequest& req, GameState& state, std::vector<Action>& path,
           int remaining, int maxSite, PlanResult& best) {
    ++best.stats.visited;
    const int score = scorePlan(req, path, state);
    ++best.stats.evaluated;
    if (isBetter(score, path, best)) {
        best.plan = path;
        best.score = score;
    }
    if (remaining <= 0) return;
    const int bound = upperBound(state, req.player, remaining, score, maxSite);
    // A tied descendant cannot improve the tie-break if it must be longer.
    if (bound < best.score || (bound == best.score && path.size() >= best.plan.size())) {
        ++best.stats.boundPruned;
        return;
    }

    ++best.stats.expanded;
    const Hand before = state.hands[req.player];
    for (const Action& a : candidates()) {
        if (!applyAction(state, req.player, a)) {
            ++best.stats.rejected;
            continue;
        }
        path.push_back(a);
        visit(req, state, path, remaining - 1, maxSite, best);
        path.pop_back();
        state.hands[req.player] = before;
        if (a.type == ActionType::Road) {
            state.edgeOwner[a.id] = kNone;
        } else {
            state.vertexOwner[a.id] = kNone;
            state.vertexLevel[a.id] = 0;
        }
    }
}
}

PlanResult planBnBSettlement(const PlanRequest& request) {
    if (request.player < 0 || request.player >= kPlayers) return {};
    using Clock = std::chrono::steady_clock;
    const auto start = Clock::now();
    PlanRequest req = request;
    req.preference = Preference::Settlement;
    GameState state = req.state;
    int maxSite = 0;
    for (int v = 0; v < kVertices; ++v)
        maxSite = std::max(maxSite, 5 + state.board.pips(v));
    PlanResult result;
    std::vector<Action> path;
    visit(req, state, path, req.horizon, maxSite, result);
    result.micros = std::chrono::duration<double, std::micro>(Clock::now() - start).count();
    return result;
}
}
