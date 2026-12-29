from enum import Enum
from typing import Dict, List

class Resource(str, Enum):
    WOOD = "WOOD"
    WOOL = "WOOL"
    GRAIN = "GRAIN"
    BRICK = "BRICK"
    ORE = "ORE"
    NONE = "NONE"

class Terrain(str, Enum):
    FOREST = "FOREST"
    PASTURE = "PASTURE"
    FIELDS = "FIELDS"
    HILLS = "HILLS"
    MOUNTAINS = "MOUNTAINS"
    WASTELAND = "WASTELAND"

TERRAIN_TO_RESOURCE: Dict[Terrain, Resource] = {
    Terrain.FOREST: Resource.WOOD,
    Terrain.PASTURE: Resource.WOOL,
    Terrain.FIELDS: Resource.GRAIN,
    Terrain.HILLS: Resource.BRICK,
    Terrain.MOUNTAINS: Resource.ORE,
    Terrain.WASTELAND: Resource.NONE,
}

# 19 Hexes: 4 Forest, 4 Pasture, 4 Fields, 3 Hills, 3 Mountains, 1 Wasteland
TERRAIN_POOL: List[Terrain] = (
    [Terrain.FOREST] * 4
    + [Terrain.PASTURE] * 4
    + [Terrain.FIELDS] * 4
    + [Terrain.HILLS] * 3
    + [Terrain.MOUNTAINS] * 3
    + [Terrain.WASTELAND] * 1
)

# 18 Dice Numbers for resource hexes
DICE_NUMBERS_POOL: List[int] = [
    2, 3, 3, 4, 4, 5, 5, 6, 6, 8, 8, 9, 9, 10, 10, 11, 11, 12
]

PIP_WEIGHTS: Dict[int, int] = {
    2: 1, 12: 1,
    3: 2, 11: 2,
    4: 3, 10: 3,
    5: 4, 9: 4,
    6: 5, 8: 5,
    0: 0
}

HIGH_PIP_NUMBERS = {6, 8}

BUILD_COSTS: Dict[str, Dict[Resource, int]] = {
    "LINK": {Resource.WOOD: 1, Resource.BRICK: 1},
    "OUTPOST": {
        Resource.WOOD: 1,
        Resource.BRICK: 1,
        Resource.GRAIN: 1,
        Resource.WOOL: 1,
    },
    "TOLL": {Resource.ORE: 2, Resource.GRAIN: 1},
}

class WorldEvent(str, Enum):
    NONE = "NONE"
    RESOURCE_BOOM = "RESOURCE_BOOM"         # +2 pips on one resource type
    RESOURCE_DROUGHT = "RESOURCE_DROUGHT"   # -2 pips (min 1)
    STORM_BLOCKADE = "STORM_BLOCKADE"       # 3 random unowned edges set to weight inf
    TECTONIC_SHIFT = "TECTONIC_SHIFT"       # 2 random hexes swap dice numbers

TOTAL_ROUNDS = 10
WORLD_EVENT_ROUNDS = {3, 5, 7, 9}
