#pragma once
#include "catan/planning.hpp"

namespace catanlan {
// Use the shared settlement objective, regardless of the caller's preference.
PlanResult planBacktrackingSettlement(const PlanRequest& request);
}
