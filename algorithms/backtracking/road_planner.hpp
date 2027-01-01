#pragma once
#include "catan/planning.hpp"

namespace catanlan {
// Optimize expansion, including settlements when they improve the plan.
PlanResult planBacktrackingRoad(const PlanRequest& request);
}
