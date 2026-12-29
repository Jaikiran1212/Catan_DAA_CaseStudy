import json
import random
import string
from typing import Dict, List
from fastapi import Depends, FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from .api.schemas import BenchmarkRequest, CreateRoomRequest, WSActionPayload
from .database import BenchmarkRun, MatchRecord, get_db, init_db
from .services.benchmark_runner import run_batch_benchmark
from .services.game_manager import GameSession

app = FastAPI(title="HexDominion Pro API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

init_db()

ACTIVE_ROOMS: Dict[str, GameSession] = {}
ROOM_CONNECTIONS: Dict[str, List[WebSocket]] = {}


def _gen_room_id() -> str:
    return "".join(random.choices(string.ascii_uppercase + string.digits, k=6))


async def _broadcast_room(room_id: str, session: GameSession) -> None:
    payload = {"type": "STATE_UPDATE", "state": session.serialize_state()}
    for ws in list(ROOM_CONNECTIONS.get(room_id, [])):
        try:
            await ws.send_json(payload)
        except Exception:
            ROOM_CONNECTIONS[room_id].remove(ws)


@app.post("/api/rooms/create")
def create_room(req: CreateRoomRequest):
    room_id = _gen_room_id()
    players_cfg = [p.model_dump() for p in req.players]
    session = GameSession(
        room_id=room_id,
        seed=req.seed,
        player_configs=players_cfg,
        preset=req.preset or "STANDARD",
    )
    ACTIVE_ROOMS[room_id] = session
    ROOM_CONNECTIONS[room_id] = []
    return {"room_id": room_id, "seed": session.board.seed, "state": session.serialize_state()}


@app.get("/api/rooms/{room_id}")
def get_room_state(room_id: str):
    session = ACTIVE_ROOMS.get(room_id.upper())
    if not session:
        raise HTTPException(status_code=404, detail="Room not found.")
    return session.serialize_state()


@app.post("/api/game/{room_id}/oracle")
def ask_daa_oracle(room_id: str, player_id: int = 0):
    session = ACTIVE_ROOMS.get(room_id.upper())
    if not session:
        raise HTTPException(status_code=404, detail="Room not found.")
    return {"recommendations": session.run_daa_oracle(player_id)}


@app.post("/api/benchmark/run")
def execute_benchmark(req: BenchmarkRequest, db: Session = Depends(get_db)):
    stats = run_batch_benchmark(num_games=req.num_games, hyperparams=req.hyperparams)
    record = BenchmarkRun(
        num_games=req.num_games,
        results_json=json.dumps(stats),
    )
    db.add(record)
    db.commit()
    return stats


@app.get("/api/benchmark/history")
def get_benchmark_history(db: Session = Depends(get_db)):
    runs = db.query(BenchmarkRun).order_by(BenchmarkRun.id.desc()).limit(10).all()
    return [
        {
            "id": r.id,
            "num_games": r.num_games,
            "created_at": r.created_at.isoformat(),
            **json.loads(r.results_json),
        }
        for r in runs
    ]


@app.get("/api/matches/history")
def get_match_history(db: Session = Depends(get_db)):
    matches = db.query(MatchRecord).order_by(MatchRecord.id.desc()).limit(15).all()
    return [
        {
            "room_id": m.room_id,
            "seed": m.seed,
            "winner_name": m.winner_name,
            "winner_algo": m.winner_algo,
            "final_scores": json.loads(m.final_scores_json),
            "created_at": m.created_at.isoformat(),
        }
        for m in matches
    ]


@app.websocket("/ws/game/{room_id}")
async def game_websocket(websocket: WebSocket, room_id: str, db: Session = Depends(get_db)):
    rid = room_id.upper()
    session = ACTIVE_ROOMS.get(rid)
    if not session:
        await websocket.close(code=4004)
        return

    await websocket.accept()
    ROOM_CONNECTIONS.setdefault(rid, []).append(websocket)
    await websocket.send_json({"type": "STATE_UPDATE", "state": session.serialize_state()})

    try:
        while True:
            raw = await websocket.receive_json()
            try:
                cmd = WSActionPayload(**raw)
                if cmd.action == "ROLL_DICE":
                    session.roll_dice()
                elif cmd.action == "END_TURN":
                    session.end_turn()
                elif cmd.action == "STEP_AI":
                    session.run_ai_turn()
                elif cmd.action == "LOAD_PRESET" and cmd.preset_name:
                    session.apply_demo_preset(cmd.preset_name)
                elif cmd.action == "RESTORE_SNAPSHOT" and cmd.snapshot_index is not None:
                    session.restore_snapshot(cmd.snapshot_index)
                else:
                    session.execute_action(
                        cmd.player_id,
                        {
                            "type": cmd.action,
                            "vertex_id": cmd.vertex_id,
                            "edge_id": cmd.edge_id,
                            "hex_id": cmd.hex_id,
                            "give_resource": cmd.give_resource,
                            "get_resource": cmd.get_resource,
                        },
                    )

                if session.phase == "GAME_OVER":
                    existing = db.query(MatchRecord).filter_by(room_id=rid).first()
                    if not existing:
                        winner = max(session.players, key=lambda pl: pl["scores"]["total_vp"])
                        db.add(
                            MatchRecord(
                                room_id=rid,
                                seed=session.board.seed,
                                winner_name=winner["name"],
                                winner_algo=winner["player_type"],
                                final_scores_json=json.dumps(
                                    {p["name"]: p["scores"] for p in session.players}
                                ),
                                history_json=json.dumps(session.history),
                            )
                        )
                        db.commit()

                await _broadcast_room(rid, session)

            except Exception as err:
                await websocket.send_json({"type": "ERROR", "message": str(err)})

    except WebSocketDisconnect:
        if websocket in ROOM_CONNECTIONS.get(rid, []):
            ROOM_CONNECTIONS[rid].remove(websocket)
