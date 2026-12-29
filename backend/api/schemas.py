from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field


class PlayerSlotConfig(BaseModel):
    name: str = "Player"
    player_type: Literal["HUMAN", "GREEDY", "DP_KNAPSACK", "DIJKSTRA", "ALPHA_BETA"] = "GREEDY"
    hyperparams: Dict[str, Any] = Field(default_factory=dict)


class CreateRoomRequest(BaseModel):
    seed: Optional[str] = Field(default=None, max_length=12)
    preset: Optional[Literal["STANDARD", "STORM_CRISIS", "FINAL_TIEBREAKER"]] = "STANDARD"
    players: List[PlayerSlotConfig] = Field(
        default_factory=lambda: [
            PlayerSlotConfig(name="You (Human)", player_type="HUMAN"),
            PlayerSlotConfig(name="GreedyBot", player_type="GREEDY"),
            PlayerSlotConfig(name="DPKnapsackBot", player_type="DP_KNAPSACK"),
            PlayerSlotConfig(name="AlphaBetaBot", player_type="ALPHA_BETA"),
        ]
    )


class WSActionPayload(BaseModel):
    action: Literal[
        "ROLL_DICE",
        "BUILD_LINK",
        "BUILD_OUTPOST",
        "PLACE_TOLL",
        "BANK_TRADE",
        "MOVE_SABOTEUR",
        "STEP_AI",
        "END_TURN",
        "LOAD_PRESET",
        "RESTORE_SNAPSHOT",
    ]
    player_id: int = 0
    vertex_id: Optional[int] = None
    edge_id: Optional[int] = None
    hex_id: Optional[int] = None
    give_resource: Optional[str] = None
    get_resource: Optional[str] = None
    preset_name: Optional[str] = None
    snapshot_index: Optional[int] = None


class BenchmarkRequest(BaseModel):
    num_games: int = Field(default=100, ge=4, le=1000)
    hyperparams: Dict[str, Dict[str, Any]] = Field(default_factory=dict)
