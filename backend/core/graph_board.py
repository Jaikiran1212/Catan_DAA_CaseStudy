import math
import random
import string
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set, Tuple
from .constants import (
    DICE_NUMBERS_POOL,
    HIGH_PIP_NUMBERS,
    PIP_WEIGHTS,
    TERRAIN_POOL,
    TERRAIN_TO_RESOURCE,
    Resource,
    Terrain,
)

@dataclass
class HexNode:
    id: int
    q: int
    r: int
    terrain: Terrain
    resource: Resource
    dice_number: int = 0
    base_pips: int = 0
    has_saboteur: bool = False
    vertex_ids: List[int] = field(default_factory=list)
    neighbor_hex_ids: List[int] = field(default_factory=list)

@dataclass
class VertexNode:
    id: int
    x: float
    y: float
    adjacent_hex_ids: List[int] = field(default_factory=list)
    adjacent_vertex_ids: List[int] = field(default_factory=list)
    incident_edge_ids: List[int] = field(default_factory=list)
    owner_id: Optional[int] = None  # Player ID (0..3)

@dataclass
class EdgeNode:
    id: int
    v1: int
    v2: int
    owner_id: Optional[int] = None      # Link owner
    toll_owner_id: Optional[int] = None # Toll marker owner
    is_blocked: bool = False            # Storm Blockade

    @property
    def weight(self) -> float:
        if self.is_blocked:
            return float("inf")
        return 1.0 + (2.0 if self.toll_owner_id is not None else 0.0)

class BoardGraph:
    def __init__(self, seed: Optional[str] = None):
        self.seed = seed or self.generate_seed()
        self.rng = random.Random(self.seed)
        self.hexes: Dict[int, HexNode] = {}
        self.vertices: Dict[int, VertexNode] = {}
        self.edges: Dict[int, EdgeNode] = {}
        self._build_planar_topology()
        self._assign_terrains_and_numbers()

    @staticmethod
    def generate_seed(length: int = 6) -> str:
        chars = string.ascii_uppercase + string.digits
        return "".join(random.choices(chars, k=length))

    def _build_planar_topology(self) -> None:
        # 1. Generate 19 axial hex coordinates: q in [-2, 2], max(-2, -q-2) <= r <= min(2, -q+2)
        axial_coords: List[Tuple[int, int]] = []
        for q in range(-2, 3):
            r_min = max(-2, -q - 2)
            r_max = min(2, -q + 2)
            for r in range(r_min, r_max + 1):
                axial_coords.append((q, r))

        coord_to_hex_id: Dict[Tuple[int, int], int] = {}
        for idx, (q, r) in enumerate(axial_coords):
            self.hexes[idx] = HexNode(
                id=idx,
                q=q,
                r=r,
                terrain=Terrain.WASTELAND,
                resource=Resource.NONE,
            )
            coord_to_hex_id[(q, r)] = idx

        # Link neighbor hexes
        axial_dirs = [(1, 0), (1, -1), (0, -1), (-1, 0), (-1, 1), (0, 1)]
        for h in self.hexes.values():
            for dq, dr in axial_dirs:
                nb = coord_to_hex_id.get((h.q + dq, h.r + dr))
                if nb is not None:
                    h.neighbor_hex_ids.append(nb)

        # 2. Derive 54 Vertices & 72 Edges via pointy-top hex corners (epsilon = 1e-3)
        vertex_lookup: List[Tuple[float, float, int]] = []
        edge_lookup: Dict[Tuple[int, int], int] = {}

        def get_or_create_vertex(x: float, y: float) -> int:
            for vx, vy, vid in vertex_lookup:
                if abs(vx - x) < 1e-3 and abs(vy - y) < 1e-3:
                    return vid
            vid = len(self.vertices)
            self.vertices[vid] = VertexNode(id=vid, x=round(x, 4), y=round(y, 4))
            vertex_lookup.append((x, y, vid))
            return vid

        size = 1.0
        for h in self.hexes.values():
            cx = size * math.sqrt(3) * (h.q + h.r / 2.0)
            cy = size * 1.5 * h.r
            corners: List[int] = []
            for i in range(6):
                angle_rad = math.radians(60 * i - 30)
                vx = cx + size * math.cos(angle_rad)
                vy = cy + size * math.sin(angle_rad)
                vid = get_or_create_vertex(vx, vy)
                corners.append(vid)
                if h.id not in self.vertices[vid].adjacent_hex_ids:
                    self.vertices[vid].adjacent_hex_ids.append(h.id)
            h.vertex_ids = corners

            for i in range(6):
                u, v = corners[i], corners[(i + 1) % 6]
                key = (min(u, v), max(u, v))
                if key not in edge_lookup:
                    eid = len(self.edges)
                    self.edges[eid] = EdgeNode(id=eid, v1=key[0], v2=key[1])
                    edge_lookup[key] = eid
                    self.vertices[key[0]].adjacent_vertex_ids.append(key[1])
                    self.vertices[key[1]].adjacent_vertex_ids.append(key[0])
                    self.vertices[key[0]].incident_edge_ids.append(eid)
                    self.vertices[key[1]].incident_edge_ids.append(eid)

    def _assign_terrains_and_numbers(self) -> None:
        terrains = list(TERRAIN_POOL)
        self.rng.shuffle(terrains)

        resource_hex_ids: List[int] = []
        for hid, terrain in enumerate(terrains):
            h = self.hexes[hid]
            h.terrain = terrain
            h.resource = TERRAIN_TO_RESOURCE[terrain]
            if terrain == Terrain.WASTELAND:
                h.dice_number = 0
                h.base_pips = 0
                h.has_saboteur = True
            else:
                resource_hex_ids.append(hid)

        numbers = list(DICE_NUMBERS_POOL)
        self.rng.shuffle(numbers)
        assigned: Dict[int, int] = {}

        # Recursive Backtracking ensuring no two adjacent hexes share 6 or 8
        def backtrack(idx: int, remaining: List[int]) -> bool:
            if idx == len(resource_hex_ids):
                return True
            hid = resource_hex_ids[idx]
            tried: Set[int] = set()
            for i, num in enumerate(remaining):
                if num in tried:
                    continue
                tried.add(num)

                if num in HIGH_PIP_NUMBERS:
                    conflict = any(
                        assigned.get(nb) in HIGH_PIP_NUMBERS
                        for nb in self.hexes[hid].neighbor_hex_ids
                    )
                    if conflict:
                        continue

                assigned[hid] = num
                next_rem = remaining[:i] + remaining[i + 1 :]
                if backtrack(idx + 1, next_rem):
                    return True
                del assigned[hid]
            return False

        if not backtrack(0, numbers):
            # Deterministic fallback if random shuffle hits dead end
            for hid, num in zip(resource_hex_ids, numbers):
                assigned[hid] = num

        for hid, num in assigned.items():
            self.hexes[hid].dice_number = num
            self.hexes[hid].base_pips = PIP_WEIGHTS[num]
