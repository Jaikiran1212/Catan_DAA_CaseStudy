import copy
import random
from dataclasses import asdict
from typing import Any, Dict, List, Optional
from ..core.ai_agents import AGENT_REGISTRY, AgentDecision
from ..core.constants import (
    BUILD_COSTS,
    TOTAL_ROUNDS,
    WORLD_EVENT_ROUNDS,
    Resource,
    WorldEvent,
)
from ..core.graph_board import BoardGraph
from ..core.rules_engine import RulesEngine


class GameSession:
    def __init__(
        self,
        room_id: str,
        seed: Optional[str],
        player_configs: List[Dict[str, Any]],
        preset: str = "STANDARD",
    ):
        self.room_id = room_id
        self.board = BoardGraph(seed=seed)
        self.rules = RulesEngine(self.board)
        self.rng = random.Random(self.board.seed)

        self.round_num: int = 1
        self.active_pid: int = 0
        self.phase: str = "ROLL"  # ROLL | ACTION | GAME_OVER
        self.last_roll: Optional[int] = None
        self.trades_this_turn: int = 0
        self.event_rounds_left: int = 0

        self.players: List[Dict[str, Any]] = []
        for idx, cfg in enumerate(player_configs[:4]):
            self.players.append(
                {
                    "id": idx,
                    "name": cfg.get("name", f"P{idx+1}"),
                    "player_type": cfg.get("player_type", "GREEDY"),
                    "hyperparams": cfg.get("hyperparams", {}),
                    "hand": {
                        Resource.WOOD: 2,
                        Resource.BRICK: 2,
                        Resource.GRAIN: 1,
                        Resource.WOOL: 1,
                        Resource.ORE: 1,
                    },
                    "scores": {
                        "yield_vp": 0,
                        "diversity_vp": 0,
                        "chain_vp": 0,
                        "network_vp": 0,
                        "total_vp": 0,
                    },
                    "longest_road_edges": [],
                }
            )

        self.logs: List[str] = [
            f"Room {self.room_id} initialized with deterministic seed '{self.board.seed}'."
        ]
        self.ai_traces: List[Dict[str, Any]] = []
        self.history: List[Dict[str, Any]] = []

        self._run_snake_draft()
        if preset != "STANDARD":
            self.apply_demo_preset(preset)
        self._recalculate_all_scores()
        self._record_snapshot("Initial Board Ready")

    def _run_snake_draft(self) -> None:
        """Round 0 Snake Draft: P0 -> P1 -> P2 -> P3 -> P3 -> P2 -> P1 -> P0."""
        draft_order = [0, 1, 2, 3, 3, 2, 1, 0]
        placement_count = {0: 0, 1: 0, 2: 0, 3: 0}

        for pid in draft_order:
            p = self.players[pid]
            algo_key = p["player_type"] if p["player_type"] != "HUMAN" else "GREEDY"
            agent = AGENT_REGISTRY[algo_key](pid, p["hyperparams"])
            v_id, e_id, decision = agent.choose_draft_placement(self.board, self.rules)

            self.board.vertices[v_id].owner_id = pid
            self.board.edges[e_id].owner_id = pid
            placement_count[pid] += 1

            # 2nd Outpost grants 1 starting resource per adjacent terrain
            if placement_count[pid] == 2:
                for hid in self.board.vertices[v_id].adjacent_hex_ids:
                    res = self.board.hexes[hid].resource
                    if res != Resource.NONE:
                        p["hand"][res] += 1

        self.logs.append("Round 0 Snake Draft completed (8 Outposts & 8 Links placed).")

    def apply_demo_preset(self, preset_name: str) -> None:
        """1-Click Scenario Loader for live Viva demonstrations."""
        if preset_name == "STORM_CRISIS":
            self.round_num = 5
            self.rules.active_event = WorldEvent.STORM_BLOCKADE
            self.event_rounds_left = 2
            unowned = [e.id for e in self.board.edges.values() if e.owner_id is None]
            for eid in self.rng.sample(unowned, min(3, len(unowned))):
                self.board.edges[eid].is_blocked = True
            for p in self.players:
                for r in [Resource.WOOD, Resource.BRICK, Resource.GRAIN, Resource.WOOL, Resource.ORE]:
                    p["hand"][r] += 2
            self.logs.append("PRESET LOADED: Round 5 Storm Blockade Crisis (3 edges blocked).")

        elif preset_name == "FINAL_TIEBREAKER":
            self.round_num = 10
            self.phase = "ACTION"
            self.last_roll = 8
            for p in self.players:
                p["hand"] = {
                    Resource.WOOD: 3,
                    Resource.BRICK: 3,
                    Resource.GRAIN: 2,
                    Resource.WOOL: 2,
                    Resource.ORE: 3,
                }
            self.logs.append("PRESET LOADED: Round 10 Final Tie-Breaker with full resource hands.")

    def _trigger_world_event(self) -> None:
        if self.event_rounds_left > 0:
            self.event_rounds_left -= 1
            if self.event_rounds_left == 0:
                self.rules.active_event = WorldEvent.NONE
                self.rules.event_target_resource = None
                for e in self.board.edges.values():
                    e.is_blocked = False

        if self.round_num in WORLD_EVENT_ROUNDS and self.active_pid == 0:
            ev = self.rng.choice(
                [
                    WorldEvent.RESOURCE_BOOM,
                    WorldEvent.RESOURCE_DROUGHT,
                    WorldEvent.STORM_BLOCKADE,
                    WorldEvent.TECTONIC_SHIFT,
                ]
            )
            self.rules.active_event = ev
            self.event_rounds_left = 2

            if ev in (WorldEvent.RESOURCE_BOOM, WorldEvent.RESOURCE_DROUGHT):
                target = self.rng.choice(
                    [Resource.WOOD, Resource.BRICK, Resource.GRAIN, Resource.WOOL, Resource.ORE]
                )
                self.rules.event_target_resource = target
                self.logs.append(f"WORLD EVENT (Round {self.round_num}): {ev.value} on {target.value}!")
            elif ev == WorldEvent.STORM_BLOCKADE:
                unowned = [e.id for e in self.board.edges.values() if e.owner_id is None]
                for eid in self.rng.sample(unowned, min(3, len(unowned))):
                    self.board.edges[eid].is_blocked = True
                self.logs.append(f"WORLD EVENT (Round {self.round_num}): STORM BLOCKADE (3 edges weight ∞)!")
            elif ev == WorldEvent.TECTONIC_SHIFT:
                res_hexes = [h for h in self.board.hexes.values() if h.dice_number > 0]
                h1, h2 = self.rng.sample(res_hexes, 2)
                h1.dice_number, h2.dice_number = h2.dice_number, h1.dice_number
                self.logs.append(
                    f"WORLD EVENT (Round {self.round_num}): TECTONIC SHIFT swapped Hex {h1.id} & Hex {h2.id}!"
                )

    def roll_dice(self) -> int:
        if self.phase != "ROLL":
            raise ValueError("Cannot roll dice outside ROLL phase.")

        self._trigger_world_event()
        roll = self.rng.randint(1, 6) + self.rng.randint(1, 6)
        self.last_roll = roll

        if roll == 7:
            # Discard half if > 7 cards & relocate Saboteur to highest-pip opponent hex
            for p in self.players:
                total_cards = sum(p["hand"].values())
                if total_cards > 7:
                    to_drop = total_cards // 2
                    for r in list(p["hand"].keys()):
                        while p["hand"][r] > 0 and to_drop > 0:
                            p["hand"][r] -= 1
                            to_drop -= 1

            for h in self.board.hexes.values():
                h.has_saboteur = False
            best_hex = max(
                self.board.hexes.values(),
                key=lambda h: h.base_pips if h.dice_number > 0 else -1,
            )
            best_hex.has_saboteur = True
            self.logs.append(f"P{self.active_pid+1} rolled 7! Saboteur moved to Hex {best_hex.id}.")
        else:
            for h in self.board.hexes.values():
                if h.dice_number == roll and not h.has_saboteur and h.resource != Resource.NONE:
                    for vid in h.vertex_ids:
                        owner = self.board.vertices[vid].owner_id
                        if owner is not None:
                            self.players[owner]["hand"][h.resource] += 1
            self.logs.append(f"P{self.active_pid+1} rolled {roll}. Resources distributed.")

        self.phase = "ACTION"
        self.trades_this_turn = 0
        self._recalculate_all_scores()
        return roll

    def execute_action(self, pid: int, act: Dict[str, Any]) -> None:
        if pid != self.active_pid:
            raise ValueError(f"Out of turn: Active player is P{self.active_pid+1}.")
        p = self.players[pid]
        atype = act["type"]

        if atype == "BUILD_LINK":
            eid = act["edge_id"]
            if eid not in self.rules.get_valid_link_edges(pid):
                raise ValueError(f"Edge {eid} is not a valid Link placement.")
            self._pay_cost(p, BUILD_COSTS["LINK"])
            self.board.edges[eid].owner_id = pid
            self.logs.append(f"{p['name']} built a Link on Edge {eid}.")

        elif atype == "BUILD_OUTPOST":
            vid = act["vertex_id"]
            if vid not in self.rules.get_valid_outpost_vertices(pid, is_draft=False):
                raise ValueError(f"Vertex {vid} violates Independent Set or Link adjacency.")
            self._pay_cost(p, BUILD_COSTS["OUTPOST"])
            self.board.vertices[vid].owner_id = pid
            self.logs.append(f"{p['name']} built an Outpost on Vertex {vid}!")

        elif atype == "PLACE_TOLL":
            eid = act["edge_id"]
            e = self.board.edges[eid]
            if e.owner_id is not None or e.toll_owner_id is not None or e.is_blocked:
                raise ValueError(f"Edge {eid} cannot hold a Toll Marker.")
            self._pay_cost(p, BUILD_COSTS["TOLL"])
            e.toll_owner_id = pid
            self.logs.append(f"{p['name']} placed a Toll Marker on Edge {eid} (+2 ORE cost).")

        elif atype == "BANK_TRADE":
            if self.trades_this_turn >= 2:
                raise ValueError("Max 2 Bank Exchanges allowed per turn.")
            give_r = Resource(act["give_resource"])
            get_r = Resource(act["get_resource"])
            if p["hand"].get(give_r, 0) < 3:
                raise ValueError(f"Need 3 {give_r.value} for Bank Exchange.")
            p["hand"][give_r] -= 3
            p["hand"][get_r] += 1
            self.trades_this_turn += 1
            self.logs.append(f"{p['name']} traded 3 {give_r.value} -> 1 {get_r.value}.")

        self._recalculate_all_scores()

    def _pay_cost(self, player: Dict[str, Any], cost: Dict[Resource, int]) -> None:
        for r, amt in cost.items():
            if player["hand"].get(r, 0) < amt:
                raise ValueError(f"Insufficient {r.value} (need {amt}).")
        for r, amt in cost.items():
            player["hand"][r] -= amt

    def run_ai_turn(self) -> Optional[Dict[str, Any]]:
        p = self.players[self.active_pid]
        if p["player_type"] == "HUMAN":
            return None

        if self.phase == "ROLL":
            self.roll_dice()

        agent_cls = AGENT_REGISTRY[p["player_type"]]
        agent = agent_cls(self.active_pid, p["hyperparams"])
        all_hands = {pl["id"]: pl["hand"] for pl in self.players}
        decision: AgentDecision = agent.decide_turn(
            self.board, self.rules, p["hand"], all_hands
        )

        for act in decision.actions:
            try:
                self.execute_action(self.active_pid, act)
            except ValueError:
                continue

        trace_entry = {
            "round": self.round_num,
            "player_id": self.active_pid,
            "player_name": p["name"],
            **asdict(decision),
        }
        self.ai_traces.append(trace_entry)
        self.end_turn()
        return trace_entry

    def run_daa_oracle(self, pid: int) -> List[Dict[str, Any]]:
        """Runs all 4 DAA algorithms simultaneously on the human player's current state."""
        p = self.players[pid]
        all_hands = {pl["id"]: pl["hand"] for pl in self.players}
        recommendations: List[Dict[str, Any]] = []
        for algo_key, cls in AGENT_REGISTRY.items():
            agent = cls(pid, p["hyperparams"])
            dec = agent.decide_turn(self.board, self.rules, p["hand"], all_hands)
            recommendations.append({"algo_key": algo_key, **asdict(dec)})
        return recommendations

    def end_turn(self) -> None:
        self._recalculate_all_scores()
        self._record_snapshot(f"End of Round {self.round_num} - P{self.active_pid+1}")

        self.active_pid = (self.active_pid + 1) % 4
        if self.active_pid == 0:
            self.round_num += 1

        if self.round_num > TOTAL_ROUNDS:
            self.phase = "GAME_OVER"
            winner = max(self.players, key=lambda pl: pl["scores"]["total_vp"])
            self.logs.append(
                f"GAME OVER! Winner: {winner['name']} ({winner['scores']['total_vp']} VP)."
            )
        else:
            self.phase = "ROLL"

    def _recalculate_all_scores(self) -> None:
        longest_map: Dict[int, int] = {}
        for p in self.players:
            length, edge_ids = self.rules.compute_longest_road(p["id"])
            longest_map[p["id"]] = length
            p["longest_road_edges"] = edge_ids

        for p in self.players:
            p["scores"] = self.rules.calculate_player_scores(p["id"], longest_map)

    def _record_snapshot(self, label: str) -> None:
        state = self.serialize_state(include_history=False)
        state["snapshot_label"] = label
        self.history.append(copy.deepcopy(state))

    def restore_snapshot(self, index: int) -> None:
        if index < 0 or index >= len(self.history):
            raise ValueError("Snapshot index out of bounds.")
        snap = copy.deepcopy(self.history[index])
        self.round_num = snap["round_num"]
        self.active_pid = snap["active_pid"]
        self.phase = snap["phase"]
        self.last_roll = snap["last_roll"]
        for h_data in snap["board"]["hexes"]:
            h = self.board.hexes[h_data["id"]]
            h.dice_number = h_data["dice_number"]
            h.has_saboteur = h_data["has_saboteur"]
        for v_data in snap["board"]["vertices"]:
            self.board.vertices[v_data["id"]].owner_id = v_data["owner_id"]
        for e_data in snap["board"]["edges"]:
            e = self.board.edges[e_data["id"]]
            e.owner_id = e_data["owner_id"]
            e.toll_owner_id = e_data["toll_owner_id"]
            e.is_blocked = e_data["is_blocked"]
        for idx, p_data in enumerate(snap["players"]):
            self.players[idx]["hand"] = {
                Resource(k): v for k, v in p_data["hand"].items()
            }
            self.players[idx]["scores"] = p_data["scores"]
        self.logs.append(f"Time-Machine restored snapshot #{index}: {snap['snapshot_label']}")

    def serialize_state(self, include_history: bool = True) -> Dict[str, Any]:
        valid_outposts = (
            self.rules.get_valid_outpost_vertices(self.active_pid, is_draft=False)
            if self.phase == "ACTION"
            else []
        )
        valid_links = (
            self.rules.get_valid_link_edges(self.active_pid)
            if self.phase == "ACTION"
            else []
        )

        payload: Dict[str, Any] = {
            "room_id": self.room_id,
            "seed": self.board.seed,
            "round_num": self.round_num,
            "total_rounds": TOTAL_ROUNDS,
            "active_pid": self.active_pid,
            "phase": self.phase,
            "last_roll": self.last_roll,
            "active_event": self.rules.active_event.value,
            "event_target_resource": (
                self.rules.event_target_resource.value
                if self.rules.event_target_resource
                else None
            ),
            "valid_outpost_vertices": valid_outposts,
            "valid_link_edges": valid_links,
            "board": {
                "hexes": [
                    {
                        "id": h.id,
                        "q": h.q,
                        "r": h.r,
                        "terrain": h.terrain.value,
                        "resource": h.resource.value,
                        "dice_number": h.dice_number,
                        "effective_pips": self.rules.get_effective_hex_pips(h.id),
                        "has_saboteur": h.has_saboteur,
                        "vertex_ids": h.vertex_ids,
                    }
                    for h in self.board.hexes.values()
                ],
                "vertices": [
                    {
                        "id": v.id,
                        "x": v.x,
                        "y": v.y,
                        "owner_id": v.owner_id,
                        "adjacent_hex_ids": v.adjacent_hex_ids,
                    }
                    for v in self.board.vertices.values()
                ],
                "edges": [
                    {
                        "id": e.id,
                        "v1": e.v1,
                        "v2": e.v2,
                        "owner_id": e.owner_id,
                        "toll_owner_id": e.toll_owner_id,
                        "is_blocked": e.is_blocked,
                    }
                    for e in self.board.edges.values()
                ],
            },
            "players": [
                {
                    "id": p["id"],
                    "name": p["name"],
                    "player_type": p["player_type"],
                    "hand": {k.value: v for k, v in p["hand"].items()},
                    "scores": p["scores"],
                    "longest_road_edges": p["longest_road_edges"],
                }
                for p in self.players
            ],
            "logs": self.logs[-30:],
            "ai_traces": self.ai_traces[-20:],
        }
        if include_history:
            payload["history_count"] = len(self.history)
        return payload
