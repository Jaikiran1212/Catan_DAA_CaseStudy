#include "settlement_planner.hpp"
#include <chrono>

namespace catanlan {
namespace {
void search(const PlanRequest& req, GameState& state, std::vector<Action>& path,
            PlanResult& best, int remaining) {
    ++best.stats.visited;
    // Stopping now is legal, even when more moves are available.
    const int score = scorePlan(req, path, state);
    ++best.stats.evaluated;
    if (isBetter(score, path, best)) {
        best.plan = path;
        best.score = score;
    }
    if (remaining <= 0) return;

    ++best.stats.expanded;
    for (const auto& action : candidates()) {
        // applyAction checks legality before making any changes.
        const auto hand = state.hands[req.player];
        if (!applyAction(state, req.player, action)) {
            ++best.stats.rejected;
            continue;
        }
        path.push_back(action);
        search(req, state, path, best, remaining - 1);
        path.pop_back();

        // A successful build always occupied a previously empty slot.
        state.hands[req.player] = hand;
        if (action.type == ActionType::Road) {
            state.edgeOwner[action.id] = kNone;
        } else {
            state.vertexOwner[action.id] = kNone;
            state.vertexLevel[action.id] = 0;
        }
    }
}
}

PlanResult planBacktrackingSettlement(const PlanRequest& request) {
    using Clock = std::chrono::steady_clock;
    const auto start = Clock::now();
    PlanResult result;
    if (request.player < 0 || request.player >= kPlayers) return result;
    PlanRequest req = request;
    req.preference = Preference::Settlement;
    GameState state = req.state;
    std::vector<Action> path;
    search(req, state, path, result, req.horizon);
    result.micros = std::chrono::duration<double, std::micro>(Clock::now() - start).count();
    return result;
}
}
