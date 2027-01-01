#pragma once
#include <functional>
#include "catan/planning.hpp"

namespace catanlan {
// Optimize expansion, including settlements when they improve the plan.
PlanResult planBacktrackingRoad(const PlanRequest& request);

enum class RoadEvent { Visit, Improve, Reject, Limit, DeadEnd, Undo };

// Synchronous, read-only view. Copy any data needed beyond the callback.
// Reject and Undo identify the attempted move; the path still describes
// the parent. Other events describe the current path (empty at the root).
struct RoadStep {
    RoadEvent event;
    const GameState& state;
    const std::vector<Action>& path;
    const Action* action;
    int score;
    int bestScore;
};
using RoadObserver = std::function<void(const RoadStep&)>;
PlanResult traceBacktrackingRoad(const PlanRequest& request, const RoadObserver& observe);
}
