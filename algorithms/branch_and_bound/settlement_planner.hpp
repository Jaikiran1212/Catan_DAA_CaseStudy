#pragma once
#include "catan/planning.hpp"

namespace catanlan {
// Optimize the shared settlement score, allowing roads to unlock new sites.
PlanResult planBnBSettlement(const PlanRequest& request);
}
