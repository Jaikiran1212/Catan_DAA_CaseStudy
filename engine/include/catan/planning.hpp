#pragma once
#include "catan/state.hpp"

// The shared problem contract. All four planners MUST use only these
// candidates, legality checks, score and tie-break.
namespace catanlan {
enum class ActionType { Settlement, Road };
struct Action { ActionType type; int id; };
enum class Preference { Settlement, Expansion };

struct PlanRequest {
    GameState state;
    int player = 0;
    Preference preference = Preference::Settlement;
    int horizon = 4;  // maximum actions in a plan
};

struct SearchStats {
    long long visited = 0, expanded = 0, evaluated = 0, rejected = 0, boundPruned = 0;
};

struct PlanResult {
    std::vector<Action> plan;  // first element is the recommendation
    int score = 0;
    SearchStats stats;
    double micros = 0;
};

using PlannerFn = PlanResult (*)(const PlanRequest&);

const std::vector<Action>& candidates();
bool isLegal(const GameState& s, int player, const Action& a);
bool applyAction(GameState& s, int player, const Action& a);  // pays the cost
bool isOpenSite(const GameState& s, int player, int v);
int scorePlan(const PlanRequest& req, const std::vector<Action>& plan, const GameState& end);
bool isBetter(int score, const std::vector<Action>& plan, const PlanResult& best);
}
