#include "road_planner.hpp"
#include <chrono>

namespace catanlan {
namespace {
void exploreExpansion(const PlanRequest& req, GameState& state, std::vector<Action>& path,
            PlanResult& best, int remaining, const RoadObserver& observe) {
    ++best.stats.visited;
    // A road may cost a point without opening a site. Evaluate stopping here.
    const int score = scorePlan(req, path, state);
    ++best.stats.evaluated;
    auto emit = [&](RoadEvent event, const Action* action = nullptr) {
        if (observe) observe({event, state, path, action, score, best.score});
    };
    emit(RoadEvent::Visit);
    if (isBetter(score, path, best)) {
        best.plan = path;
        best.score = score;
        emit(RoadEvent::Improve);
    }
    if (remaining <= 0) {
        emit(RoadEvent::Limit);
        return;
    }
    bool moved = false;

    ++best.stats.expanded;
    const Hand hand = state.hands[req.player];
    for (const auto& action : candidates()) {
        // applyAction checks legality before making any changes.
        if (!applyAction(state, req.player, action)) {
            ++best.stats.rejected;
            emit(RoadEvent::Reject, &action);
            continue;
        }
        moved = true;
        path.push_back(action);
        exploreExpansion(req, state, path, best, remaining - 1, observe);
        path.pop_back();

        // A successful build always occupied a previously empty slot.
        state.hands[req.player] = hand;
        if (action.type == ActionType::Road) {
            state.edgeOwner[action.id] = kNone;
        } else {
            state.vertexOwner[action.id] = kNone;
            state.vertexLevel[action.id] = 0;
        }
        emit(RoadEvent::Undo, &action);
    }
    if (!moved) emit(RoadEvent::DeadEnd);
}
}

PlanResult planBacktrackingRoad(const PlanRequest& request) {
    return traceBacktrackingRoad(request, {});
}

PlanResult traceBacktrackingRoad(const PlanRequest& request, const RoadObserver& observe) {
    using Clock = std::chrono::steady_clock;
    const auto start = Clock::now();
    PlanResult result;
    if (request.player < 0 || request.player >= kPlayers) return result;
    PlanRequest req = request;
    req.preference = Preference::Expansion;
    GameState state = req.state;
    std::vector<Action> path;
    exploreExpansion(req, state, path, result, req.horizon, observe);
    result.micros = std::chrono::duration<double, std::micro>(Clock::now() - start).count();
    return result;
}
}
