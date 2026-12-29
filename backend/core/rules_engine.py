import math
from collections import deque
from typing import Dict, List, Optional, Set, Tuple
from .constants import PIP_WEIGHTS, Resource, WorldEvent
from .graph_board import BoardGraph

class RulesEngine:
    def __init__(self, board: BoardGraph):
        self.board = board
        self.active_event: WorldEvent = WorldEvent.NONE
        self.event_target_resource: Optional[Resource] = None

    def get_effective_hex_pips(self, hex_id: int) -> int:
        h = self.board.hexes[hex_id]
        if h.has_saboteur or h.dice_number == 0:
            return 0
        pips = PIP_WEIGHTS[h.dice_number]
        if (
            self.active_event == WorldEvent.RESOURCE_BOOM
            and h.resource == self.event_target_resource
        ):
            pips += 2
        elif (
            self.active_event == WorldEvent.RESOURCE_DROUGHT
            and h.resource == self.event_target_resource
        ):
            pips = max(1, pips - 2)
        return pips

    def get_valid_outpost_vertices(
        self, pid: int, is_draft: bool = False
    ) -> List[int]:
        """O(1) per vertex: Enforces Independent Set & Link adjacency."""
        valid: List[int] = []
        for vid, v in self.board.vertices.items():
            if v.owner_id is not None:
                continue
            # Independent Set Rule: zero adjacent Outposts
            if any(
                self.board.vertices[nb].owner_id is not None
                for nb in v.adjacent_vertex_ids
            ):
                continue
            if is_draft:
                valid.append(vid)
            else:
                # Must connect to at least one owned Link
                has_own_link = any(
                    self.board.edges[eid].owner_id == pid
                    for eid in v.incident_edge_ids
                )
                if has_own_link:
                    valid.append(vid)
        return valid

    def get_valid_link_edges(
        self, pid: int, anchor_vertex: Optional[int] = None
    ) -> List[int]:
        """Returns unowned, unblocked edges connected to the player's network."""
        valid: List[int] = []
        for eid, e in self.board.edges.items():
            if e.owner_id is not None or e.is_blocked:
                continue
            if anchor_vertex is not None:
                if e.v1 == anchor_vertex or e.v2 == anchor_vertex:
                    valid.append(eid)
                continue

            connected = False
            for vid in (e.v1, e.v2):
                v = self.board.vertices[vid]
                if v.owner_id == pid:
                    connected = True
                    break
                # Can extend through a vertex unless blocked by an opponent's Outpost
                if v.owner_id is None and any(
                    self.board.edges[inc].owner_id == pid
                    for inc in v.incident_edge_ids
                ):
                    connected = True
                    break
            if connected:
                valid.append(eid)
        return valid

    def compute_longest_road(self, pid: int) -> Tuple[int, List[int]]:
        """
        DFS with Backtracking: Finds longest simple edge path (edges never reused,
        vertices may be revisited in figure-8 loops). Returns (length, ordered_edge_ids).
        """
        owned_edges = [
            e for e in self.board.edges.values() if e.owner_id == pid
        ]
        if not owned_edges:
            return 0, []

        adj: Dict[int, List[Tuple[int, int]]] = {}
        for e in owned_edges:
            adj.setdefault(e.v1, []).append((e.v2, e.id))
            adj.setdefault(e.v2, []).append((e.v1, e.id))

        best_path: List[int] = []

        def dfs(curr_v: int, visited_edges: Set[int], path: List[int]) -> None:
            nonlocal best_path
            if len(path) > len(best_path):
                best_path = list(path)

            # Opponent Outpost breaks continuous road traversal through curr_v
            v_owner = self.board.vertices[curr_v].owner_id
            if len(path) > 0 and v_owner is not None and v_owner != pid:
                return

            for nxt_v, eid in adj.get(curr_v, []):
                if eid not in visited_edges:
                    visited_edges.add(eid)
                    path.append(eid)
                    dfs(nxt_v, visited_edges, path)
                    path.pop()
                    visited_edges.remove(eid)

        for start_v in adj:
            dfs(start_v, set(), [])

        return len(best_path), best_path

    def check_network_connected(self, pid: int) -> bool:
        """BFS O(V + E): Verifies single-component connectivity across owned Outposts (min 3)."""
        owned_outposts = [
            vid for vid, v in self.board.vertices.items() if v.owner_id == pid
        ]
        if len(owned_outposts) < 3:
            return False

        adj: Dict[int, List[int]] = {}
        for e in self.board.edges.values():
            if e.owner_id == pid:
                adj.setdefault(e.v1, []).append(e.v2)
                adj.setdefault(e.v2, []).append(e.v1)

        visited: Set[int] = {owned_outposts[0]}
        queue = deque([owned_outposts[0]])

        while queue:
            curr = queue.popleft()
            v_owner = self.board.vertices[curr].owner_id
            if curr != owned_outposts[0] and v_owner is not None and v_owner != pid:
                continue
            for nxt in adj.get(curr, []):
                if nxt not in visited:
                    visited.add(nxt)
                    queue.append(nxt)

        return all(oid in visited for oid in owned_outposts)

    def calculate_player_scores(
        self, pid: int, all_longest_lengths: Dict[int, int]
    ) -> Dict[str, int]:
        """Computes the 4 competing Multi-Objective VP axes."""
        owned_outposts = [
            v for v in self.board.vertices.values() if v.owner_id == pid
        ]

        # 1. Outpost Yield (Weighted Independent Set)
        total_pips = 0
        distinct_resources: Set[Resource] = set()
        for v in owned_outposts:
            for hid in v.adjacent_hex_ids:
                h = self.board.hexes[hid]
                total_pips += self.get_effective_hex_pips(hid)
                if h.resource != Resource.NONE:
                    distinct_resources.add(h.resource)
        yield_vp = math.floor(total_pips / 3) + len(owned_outposts)

        # 2. Resource Diversity (Minimum Set Cover)
        n_res = len(distinct_resources)
        diversity_vp = 7 if n_res >= 5 else (4 if n_res == 4 else (2 if n_res == 3 else 0))

        # 3. Longest Supply Chain (DFS with Backtracking, min length 4)
        my_len = all_longest_lengths.get(pid, 0)
        max_len = max(all_longest_lengths.values(), default=0)
        chain_vp = 3 if (my_len >= 4 and my_len == max_len) else 0

        # 4. Network Connectivity (BFS Connected Components)
        network_vp = 2 if self.check_network_connected(pid) else 0

        return {
            "yield_vp": yield_vp,
            "diversity_vp": diversity_vp,
            "chain_vp": chain_vp,
            "network_vp": network_vp,
            "total_vp": yield_vp + diversity_vp + chain_vp + network_vp,
        }
