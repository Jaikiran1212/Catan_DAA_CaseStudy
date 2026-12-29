import copy
import heapq
import time
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Set, Tuple
from .constants import BUILD_COSTS, Resource
from .graph_board import BoardGraph
from .rules_engine import RulesEngine


@dataclass
class AgentDecision:
    bot_name: str
    algorithm_tag: str
    big_o: str
    actions: List[Dict[str, Any]]
    runtime_ms: float
    nodes_explored: int
    predicted_vp_gain: float
    decision_trace: Dict[str, Any]


class BaseDAAAgent:
    bot_name: str = "BaseBot"
    algorithm_tag: str = "BASE"
    big_o: str = "O(1)"

    def __init__(self, pid: int, hyperparams: Optional[Dict[str, Any]] = None):
        self.pid = pid
        self.hyperparams = hyperparams or {}

    def _current_resources(self, board: BoardGraph) -> Set[Resource]:
        owned: Set[Resource] = set()
        for v in board.vertices.values():
            if v.owner_id == self.pid:
                for hid in v.adjacent_hex_ids:
                    res = board.hexes[hid].resource
                    if res != Resource.NONE:
                        owned.add(res)
        return owned

    def _score_vertex(
        self,
        vid: int,
        board: BoardGraph,
        rules: RulesEngine,
        diversity_weight: float = 3.5,
    ) -> Tuple[float, int, int]:
        v = board.vertices[vid]
        current_res = self._current_resources(board)
        pip_sum = 0
        new_res: Set[Resource] = set()
        for hid in v.adjacent_hex_ids:
            pip_sum += rules.get_effective_hex_pips(hid)
            res = board.hexes[hid].resource
            if res != Resource.NONE and res not in current_res:
                new_res.add(res)
        score = pip_sum + diversity_weight * len(new_res)
        return round(score, 3), pip_sum, len(new_res)

    def choose_draft_placement(
        self, board: BoardGraph, rules: RulesEngine
    ) -> Tuple[int, int, AgentDecision]:
        """Places 1 free Outpost + 1 adjacent Link during Round 0 Snake Draft."""
        t0 = time.perf_counter()
        div_w = float(self.hyperparams.get("diversity_weight", 3.5))
        valid_vs = rules.get_valid_outpost_vertices(self.pid, is_draft=True)

        ranked: List[Dict[str, Any]] = []
        for vid in valid_vs:
            score, pips, new_types = self._score_vertex(vid, board, rules, div_w)
            ranked.append(
                {
                    "vertex_id": vid,
                    "score": score,
                    "pips": pips,
                    "new_resource_types": new_types,
                }
            )
        ranked.sort(key=lambda x: x["score"], reverse=True)
        best_v = ranked[0]["vertex_id"]
        valid_edges = rules.get_valid_link_edges(self.pid, anchor_vertex=best_v)
        best_e = valid_edges[0]

        elapsed_ms = round((time.perf_counter() - t0) * 1000, 4)
        decision = AgentDecision(
            bot_name=self.bot_name,
            algorithm_tag=self.algorithm_tag,
            big_o=self.big_o,
            actions=[
                {"type": "DRAFT_OUTPOST", "vertex_id": best_v},
                {"type": "DRAFT_LINK", "edge_id": best_e},
            ],
            runtime_ms=elapsed_ms,
            nodes_explored=len(valid_vs),
            predicted_vp_gain=round(ranked[0]["score"] / 3.0 + 1.0, 2),
            decision_trace={
                "phase": "SNAKE_DRAFT",
                "ranked_candidates": ranked[:8],
                "selected_vertex": best_v,
                "selected_edge": best_e,
            },
        )
        return best_v, best_e, decision

    def decide_turn(
        self,
        board: BoardGraph,
        rules: RulesEngine,
        hand: Dict[Resource, int],
        all_hands: Dict[int, Dict[Resource, int]],
    ) -> AgentDecision:
        raise NotImplementedError


# ==============================================================================
# BOT 1: GreedyBot — Greedy O(V log V)
# ==============================================================================
class GreedyBot(BaseDAAAgent):
    bot_name = "GreedyBot"
    algorithm_tag = "Greedy Selection"
    big_o = "O(V log V)"

    def decide_turn(
        self,
        board: BoardGraph,
        rules: RulesEngine,
        hand: Dict[Resource, int],
        all_hands: Dict[int, Dict[Resource, int]],
    ) -> AgentDecision:
        t0 = time.perf_counter()
        div_w = float(self.hyperparams.get("diversity_weight", 3.5))
        sim_hand = dict(hand)
        actions: List[Dict[str, Any]] = []
        nodes_explored = 0

        # 1. Rank all valid Outpost spots greedily
        valid_outposts = rules.get_valid_outpost_vertices(self.pid, is_draft=False)
        ranked_vertices: List[Dict[str, Any]] = []
        for vid in valid_outposts:
            nodes_explored += 1
            score, pips, new_types = self._score_vertex(vid, board, rules, div_w)
            ranked_vertices.append(
                {
                    "vertex_id": vid,
                    "score": score,
                    "pips": pips,
                    "new_types": new_types,
                }
            )
        ranked_vertices.sort(key=lambda x: x["score"], reverse=True)

        can_build_outpost = all(
            sim_hand.get(r, 0) >= amt for r, amt in BUILD_COSTS["OUTPOST"].items()
        )
        if can_build_outpost and ranked_vertices:
            chosen = ranked_vertices[0]["vertex_id"]
            for r, amt in BUILD_COSTS["OUTPOST"].items():
                sim_hand[r] -= amt
            actions.append({"type": "BUILD_OUTPOST", "vertex_id": chosen})

        # 2. Rank valid Links toward highest-scoring future Independent Set vertices
        valid_links = rules.get_valid_link_edges(self.pid)
        ranked_edges: List[Dict[str, Any]] = []
        for eid in valid_links:
            nodes_explored += 1
            e = board.edges[eid]
            edge_score = max(
                self._score_vertex(e.v1, board, rules, div_w)[0],
                self._score_vertex(e.v2, board, rules, div_w)[0],
            )
            ranked_edges.append({"edge_id": eid, "score": edge_score})
        ranked_edges.sort(key=lambda x: x["score"], reverse=True)

        can_build_link = all(
            sim_hand.get(r, 0) >= amt for r, amt in BUILD_COSTS["LINK"].items()
        )
        if can_build_link and ranked_edges:
            chosen_e = ranked_edges[0]["edge_id"]
            for r, amt in BUILD_COSTS["LINK"].items():
                sim_hand[r] -= amt
            actions.append({"type": "BUILD_LINK", "edge_id": chosen_e})

        # 3. Opportunistic Toll placement
        can_build_toll = all(
            sim_hand.get(r, 0) >= amt for r, amt in BUILD_COSTS["TOLL"].items()
        )
        unowned_tolls = [
            e.id
            for e in board.edges.values()
            if e.owner_id is None and e.toll_owner_id is None and not e.is_blocked
        ]
        if can_build_toll and unowned_tolls:
            actions.append({"type": "PLACE_TOLL", "edge_id": unowned_tolls[0]})

        vp_gain = sum(
            2.5
            if a["type"] == "BUILD_OUTPOST"
            else (1.0 if a["type"] == "PLACE_TOLL" else 0.75)
            for a in actions
        )
        elapsed_ms = round((time.perf_counter() - t0) * 1000, 4)

        return AgentDecision(
            bot_name=self.bot_name,
            algorithm_tag=self.algorithm_tag,
            big_o=self.big_o,
            actions=actions,
            runtime_ms=elapsed_ms,
            nodes_explored=max(1, nodes_explored),
            predicted_vp_gain=round(vp_gain, 2),
            decision_trace={
                "diversity_weight": div_w,
                "ranked_vertices": ranked_vertices[:10],
                "ranked_edges": ranked_edges[:10],
            },
        )


# ==============================================================================
# BOT 2: DPKnapsackBot — 0/1 Knapsack Dynamic Programming O(N x W)
# ==============================================================================
class DPKnapsackBot(BaseDAAAgent):
    bot_name = "DPKnapsackBot"
    algorithm_tag = "0/1 Knapsack DP"
    big_o = "O(N × W)"

    def decide_turn(
        self,
        board: BoardGraph,
        rules: RulesEngine,
        hand: Dict[Resource, int],
        all_hands: Dict[int, Dict[Resource, int]],
    ) -> AgentDecision:
        t0 = time.perf_counter()
        div_w = float(self.hyperparams.get("diversity_weight", 3.5))

        # Generate candidate build items with resource weight w_i and strategic value v_i
        items: List[Dict[str, Any]] = []

        for vid in rules.get_valid_outpost_vertices(self.pid, is_draft=False):
            sc, _, _ = self._score_vertex(vid, board, rules, div_w)
            items.append(
                {
                    "label": f"Outpost@V{vid}",
                    "action": {"type": "BUILD_OUTPOST", "vertex_id": vid},
                    "cost": BUILD_COSTS["OUTPOST"],
                    "weight": 4,
                    "value": round(10.0 + sc, 2),
                }
            )

        for eid in rules.get_valid_link_edges(self.pid)[:8]:
            e = board.edges[eid]
            sc = max(
                self._score_vertex(e.v1, board, rules, div_w)[0],
                self._score_vertex(e.v2, board, rules, div_w)[0],
            )
            items.append(
                {
                    "label": f"Link@E{eid}",
                    "action": {"type": "BUILD_LINK", "edge_id": eid},
                    "cost": BUILD_COSTS["LINK"],
                    "weight": 2,
                    "value": round(4.0 + 0.5 * sc, 2),
                }
            )

        for eid, e in board.edges.items():
            if e.owner_id is None and e.toll_owner_id is None and not e.is_blocked:
                items.append(
                    {
                        "label": f"Toll@E{eid}",
                                                "action": {"type": "PLACE_TOLL", "edge_id": eid},
                        "cost": BUILD_COSTS["TOLL"],
                        "weight": 3,
                        "value": 5.5,
                    }
                )
                break  # Top candidate toll edge

        # Total resource budget W (capped at 12 for crisp DP matrix inspection)
        W = min(12, sum(v for k, v in hand.items() if k != Resource.NONE))
        N = len(items)

        # Build 2D DP Matrix dp[i][w] + exact resource feasibility tracking
        dp: List[List[float]] = [[0.0] * (W + 1) for _ in range(N + 1)]
        rem_res: List[List[Optional[Dict[Resource, int]]]] = [
            [None] * (W + 1) for _ in range(N + 1)
        ]
        for w in range(W + 1):
            rem_res[0][w] = dict(hand)

        nodes_explored = 0
        for i in range(1, N + 1):
            item = items[i - 1]
            iw = item["weight"]
            iv = item["value"]
            icost = item["cost"]

            for w in range(W + 1):
                nodes_explored += 1
                # Option 1: Exclude item i
                dp[i][w] = dp[i - 1][w]
                rem_res[i][w] = (
                    dict(rem_res[i - 1][w]) if rem_res[i - 1][w] is not None else None
                )

                # Option 2: Include item i if weight fits and exact resources exist
                if w >= iw and rem_res[i - 1][w - iw] is not None:
                    prev_hand = rem_res[i - 1][w - iw]
                    affordable = all(
                        prev_hand.get(r, 0) >= amt for r, amt in icost.items()
                    )
                    if affordable and dp[i - 1][w - iw] + iv > dp[i][w]:
                        dp[i][w] = round(dp[i - 1][w - iw] + iv, 2)
                        new_hand = dict(prev_hand)
                        for r, amt in icost.items():
                            new_hand[r] -= amt
                        rem_res[i][w] = new_hand

        # Backtrack selected items from dp[N][W]
        selected_indices: List[int] = []
        curr_w = W
        for i in range(N, 0, -1):
            if dp[i][curr_w] != dp[i - 1][curr_w]:
                selected_indices.append(i - 1)
                curr_w -= items[i - 1]["weight"]
        selected_indices.reverse()

        selected_actions = [items[idx]["action"] for idx in selected_indices]
        selected_labels = [items[idx]["label"] for idx in selected_indices]
        elapsed_ms = round((time.perf_counter() - t0) * 1000, 4)

        return AgentDecision(
            bot_name=self.bot_name,
            algorithm_tag=self.algorithm_tag,
            big_o=self.big_o,
            actions=selected_actions,
            runtime_ms=elapsed_ms,
            nodes_explored=max(1, nodes_explored),
            predicted_vp_gain=round(dp[N][W] / 5.0, 2),
            decision_trace={
                "capacity_W": W,
                "num_items_N": N,
                "item_labels": [it["label"] for it in items],
                "item_weights": [it["weight"] for it in items],
                "item_values": [it["value"] for it in items],
                "dp_matrix": dp,
                "selected_items": selected_labels,
                "optimal_value": dp[N][W],
            },
        )


# ==============================================================================
# BOT 3: NetworkStrategistBot — Dijkstra's Shortest Path O((V + E) log V)
# ==============================================================================
class NetworkStrategistBot(BaseDAAAgent):
    bot_name = "NetworkStrategistBot"
    algorithm_tag = "Dijkstra Shortest Path"
    big_o = "O((V + E) log V)"

    def _dijkstra_from_network(
        self, board: BoardGraph
    ) -> Tuple[Dict[int, float], Dict[int, Optional[int]], Dict[int, Optional[int]], int]:
        """Runs Dijkstra via heapq from all vertices connected to the player's network."""
        dist: Dict[int, float] = {vid: float("inf") for vid in board.vertices}
        prev_v: Dict[int, Optional[int]] = {vid: None for vid in board.vertices}
        prev_e: Dict[int, Optional[int]] = {vid: None for vid in board.vertices}
        pq: List[Tuple[float, int]] = []

        # Seed sources: vertices owned by pid or incident to pid's links
        sources: Set[int] = set()
        for vid, v in board.vertices.items():
            if v.owner_id == self.pid:
                sources.add(vid)
        for e in board.edges.values():
            if e.owner_id == self.pid:
                sources.add(e.v1)
                sources.add(e.v2)

        for s in sources:
            dist[s] = 0.0
            heapq.heappush(pq, (0.0, s))

        nodes_popped = 0
        while pq:
            d, u = heapq.heappop(pq)
            if d > dist[u]:
                continue
            nodes_popped += 1

            # Cannot route through an opponent's Outpost
            u_owner = board.vertices[u].owner_id
            if u not in sources and u_owner is not None and u_owner != self.pid:
                continue

            for eid in board.vertices[u].incident_edge_ids:
                e = board.edges[eid]
                if e.is_blocked:
                    continue
                if e.owner_id is not None and e.owner_id != self.pid:
                    continue
                v = e.v2 if e.v1 == u else e.v1
                step_cost = 0.0 if e.owner_id == self.pid else e.weight
                if dist[u] + step_cost < dist[v]:
                    dist[v] = dist[u] + step_cost
                    prev_v[v] = u
                    prev_e[v] = eid
                    heapq.heappush(pq, (dist[v], v))

        return dist, prev_v, prev_e, nodes_popped

    def decide_turn(
        self,
        board: BoardGraph,
        rules: RulesEngine,
        hand: Dict[Resource, int],
        all_hands: Dict[int, Dict[Resource, int]],
    ) -> AgentDecision:
        t0 = time.perf_counter()
        div_w = float(self.hyperparams.get("diversity_weight", 3.5))
        sim_hand = dict(hand)
        actions: List[Dict[str, Any]] = []

        # 1. Build an Outpost immediately if already valid & affordable
        valid_outposts = rules.get_valid_outpost_vertices(self.pid, is_draft=False)
        if valid_outposts and all(
            sim_hand.get(r, 0) >= amt for r, amt in BUILD_COSTS["OUTPOST"].items()
        ):
            best_v = max(
                valid_outposts,
                key=lambda vid: self._score_vertex(vid, board, rules, div_w)[0],
            )
            for r, amt in BUILD_COSTS["OUTPOST"].items():
                sim_hand[r] -= amt
            actions.append({"type": "BUILD_OUTPOST", "vertex_id": best_v})

        # 2. Run Dijkstra to find minimum-cost path to top-3 Independent Set targets
        dist, prev_v, prev_e, nodes_explored = self._dijkstra_from_network(board)
        target_candidates = rules.get_valid_outpost_vertices(self.pid, is_draft=True)
        scored_targets: List[Tuple[float, int, float, float]] = []
        for vid in target_candidates:
            if 0 < dist[vid] < float("inf"):
                sc, _, _ = self._score_vertex(vid, board, rules, div_w)
                efficiency = round(sc / dist[vid], 3)
                scored_targets.append((efficiency, vid, dist[vid], sc))
        scored_targets.sort(reverse=True)
        top_3 = scored_targets[:3]

        shortest_edge_seq: List[int] = []
        chosen_target: Optional[int] = None
        if top_3:
            _, chosen_target, _, _ = top_3[0]
            curr: Optional[int] = chosen_target
            while curr is not None and prev_e[curr] is not None:
                shortest_edge_seq.append(prev_e[curr])
                curr = prev_v[curr]
            shortest_edge_seq.reverse()

        # Build the first edge along Dijkstra's shortest path if affordable
        if (
            shortest_edge_seq
            and board.edges[shortest_edge_seq[0]].owner_id is None
            and all(sim_hand.get(r, 0) >= amt for r, amt in BUILD_COSTS["LINK"].items())
        ):
            first_edge = shortest_edge_seq[0]
            for r, amt in BUILD_COSTS["LINK"].items():
                sim_hand[r] -= amt
            actions.append({"type": "BUILD_LINK", "edge_id": first_edge})

        elapsed_ms = round((time.perf_counter() - t0) * 1000, 4)
        return AgentDecision(
            bot_name=self.bot_name,
            algorithm_tag=self.algorithm_tag,
            big_o=self.big_o,
            actions=actions,
            runtime_ms=elapsed_ms,
            nodes_explored=max(1, nodes_explored),
            predicted_vp_gain=round(
                sum(2.5 if a["type"] == "BUILD_OUTPOST" else 0.9 for a in actions), 2
            ),
            decision_trace={
                "target_vertex": chosen_target,
                "shortest_path_edges": shortest_edge_seq,
                "top_3_targets": [
                    {"vertex_id": t[1], "cost": t[2], "score": t[3], "ratio": t[0]}
                    for t in top_3
                ],
                "distance_map": {
                    str(k): v
                    for k, v in dist.items()
                    if v < float("inf")
                },
            },
        )


# ==============================================================================
# BOT 4: MinimaxAlphaBetaBot — Game Tree + Alpha-Beta Pruning O(b^d)
# ==============================================================================
class MinimaxAlphaBetaBot(BaseDAAAgent):
    bot_name = "MinimaxAlphaBetaBot"
    algorithm_tag = "Alpha-Beta Pruning"
    big_o = "O(b^d)"

    def _generate_candidate_moves(
        self, pid: int, board: BoardGraph, rules: RulesEngine, hand: Dict[Resource, int]
    ) -> List[List[Dict[str, Any]]]:
        moves: List[List[Dict[str, Any]]] = [[]]  # Pass option

        if all(hand.get(r, 0) >= amt for r, amt in BUILD_COSTS["OUTPOST"].items()):
            for vid in rules.get_valid_outpost_vertices(pid, is_draft=False)[:4]:
                                moves.append([{"type": "BUILD_OUTPOST", "vertex_id": vid}])

        if all(hand.get(r, 0) >= amt for r, amt in BUILD_COSTS["LINK"].items()):
            for eid in rules.get_valid_link_edges(pid)[:4]:
                moves.append([{"type": "BUILD_LINK", "edge_id": eid}])

        if all(hand.get(r, 0) >= amt for r, amt in BUILD_COSTS["TOLL"].items()):
            for eid, e in board.edges.items():
                if e.owner_id is None and e.toll_owner_id is None and not e.is_blocked:
                    moves.append([{"type": "PLACE_TOLL", "edge_id": eid}])
                    break

        return moves

    def _apply_sim_move(
        self, pid: int, board: BoardGraph, move: List[Dict[str, Any]]
    ) -> None:
        for act in move:
            if act["type"] == "BUILD_OUTPOST":
                board.vertices[act["vertex_id"]].owner_id = pid
            elif act["type"] == "BUILD_LINK":
                board.edges[act["edge_id"]].owner_id = pid
            elif act["type"] == "PLACE_TOLL":
                board.edges[act["edge_id"]].toll_owner_id = pid

    def _evaluate_board_state(self, board: BoardGraph, rules: RulesEngine) -> float:
        lengths = {
            p: rules.compute_longest_road(p)[0] for p in range(4)
        }
        my_vp = rules.calculate_player_scores(self.pid, lengths)["total_vp"]
        opp_max = max(
            rules.calculate_player_scores(p, lengths)["total_vp"]
            for p in range(4)
            if p != self.pid
        )
        # Add fractional potential for owned links
        my_links = sum(1 for e in board.edges.values() if e.owner_id == self.pid)
        return round(my_vp - 0.5 * opp_max + 0.15 * my_links, 3)

    def decide_turn(
        self,
        board: BoardGraph,
        rules: RulesEngine,
        hand: Dict[Resource, int],
        all_hands: Dict[int, Dict[Resource, int]],
    ) -> AgentDecision:
        t0 = time.perf_counter()
        max_depth = int(self.hyperparams.get("lookahead_depth", 2))
        next_opp = (self.pid + 1) % 4

        stats = {"branches_evaluated": 0, "pruned_cutoffs": 0}
        best_move: List[Dict[str, Any]] = []

        def alphabeta(
            sim_board: BoardGraph,
            depth: int,
            alpha: float,
            beta: float,
            maximizing: bool,
        ) -> float:
            nonlocal best_move
            sim_rules = RulesEngine(sim_board)
            sim_rules.active_event = rules.active_event
            sim_rules.event_target_resource = rules.event_target_resource

            if depth == 0:
                stats["branches_evaluated"] += 1
                return self._evaluate_board_state(sim_board, sim_rules)

            active_p = self.pid if maximizing else next_opp
            active_hand = all_hands.get(active_p, hand)
            cand_moves = self._generate_candidate_moves(
                active_p, sim_board, sim_rules, active_hand
            )

            if maximizing:
                value = float("-inf")
                for idx, mv in enumerate(cand_moves):
                    b_copy = copy.deepcopy(sim_board)
                    self._apply_sim_move(active_p, b_copy, mv)
                    score = alphabeta(b_copy, depth - 1, alpha, beta, False)
                    if score > value:
                        value = score
                        if depth == max_depth:
                            best_move = mv
                    alpha = max(alpha, value)
                    if beta <= alpha:
                        stats["pruned_cutoffs"] += len(cand_moves) - idx - 1
                        break
                return value
            else:
                value = float("inf")
                for idx, mv in enumerate(cand_moves):
                    b_copy = copy.deepcopy(sim_board)
                    self._apply_sim_move(active_p, b_copy, mv)
                    score = alphabeta(b_copy, depth - 1, alpha, beta, True)
                    value = min(value, score)
                    beta = min(beta, value)
                    if beta <= alpha:
                        stats["pruned_cutoffs"] += len(cand_moves) - idx - 1
                        break
                return value

        root_val = alphabeta(
            board, max_depth, float("-inf"), float("inf"), True
        )
        baseline_val = self._evaluate_board_state(board, rules)
        elapsed_ms = round((time.perf_counter() - t0) * 1000, 4)

        return AgentDecision(
            bot_name=self.bot_name,
            algorithm_tag=self.algorithm_tag,
            big_o=self.big_o,
            actions=best_move,
            runtime_ms=elapsed_ms,
            nodes_explored=max(1, stats["branches_evaluated"]),
            predicted_vp_gain=round(max(0.0, root_val - baseline_val), 2),
            decision_trace={
                "lookahead_depth": max_depth,
                "branches_evaluated": stats["branches_evaluated"],
                "pruned_cutoffs": stats["pruned_cutoffs"],
                "pruning_efficiency_pct": round(
                    100.0
                    * stats["pruned_cutoffs"]
                    / max(1, stats["branches_evaluated"] + stats["pruned_cutoffs"]),
                    1,
                ),
                "minimax_eval": root_val,
            },
        )


AGENT_REGISTRY = {
    "GREEDY": GreedyBot,
    "DP_KNAPSACK": DPKnapsackBot,
    "DIJKSTRA": NetworkStrategistBot,
    "ALPHA_BETA": MinimaxAlphaBetaBot,
}
