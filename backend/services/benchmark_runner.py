from concurrent.futures import ThreadPoolExecutor
from typing import Any, Dict, List, Optional
from .game_manager import GameSession


def _simulate_single_match(
    match_idx: int, hyperparams: Dict[str, Dict[str, Any]]
) -> Dict[str, Any]:
    # Rotate seating order every match to eliminate first-turn bias
    base_slots = [
        {"name": "GreedyBot", "player_type": "GREEDY", "hyperparams": hyperparams.get("GREEDY", {})},
        {"name": "DPKnapsackBot", "player_type": "DP_KNAPSACK", "hyperparams": hyperparams.get("DP_KNAPSACK", {})},
        {"name": "NetworkStrategistBot", "player_type": "DIJKSTRA", "hyperparams": hyperparams.get("DIJKSTRA", {})},
        {"name": "MinimaxAlphaBetaBot", "player_type": "ALPHA_BETA", "hyperparams": hyperparams.get("ALPHA_BETA", {})},
    ]
    shift = match_idx % 4
    rotated = base_slots[shift:] + base_slots[:shift]

    session = GameSession(
        room_id=f"SIM{match_idx:04d}",
        seed=f"S{match_idx:05d}",
        player_configs=rotated,
    )

    runtime_by_algo: Dict[str, List[float]] = {
        "GREEDY": [],
        "DP_KNAPSACK": [],
        "DIJKSTRA": [],
        "ALPHA_BETA": [],
    }
    nodes_by_algo: Dict[str, List[int]] = {
        "GREEDY": [],
        "DP_KNAPSACK": [],
        "DIJKSTRA": [],
        "ALPHA_BETA": [],
    }

    while session.phase != "GAME_OVER":
        algo_type = session.players[session.active_pid]["player_type"]
        trace = session.run_ai_turn()
        if trace:
            runtime_by_algo[algo_type].append(trace["runtime_ms"])
            nodes_by_algo[algo_type].append(trace["nodes_explored"])

    winner = max(session.players, key=lambda p: p["scores"]["total_vp"])
    algo_summary = {}
    for p in session.players:
        atype = p["player_type"]
        rts = runtime_by_algo[atype]
        nds = nodes_by_algo[atype]
        algo_summary[atype] = {
            "total_vp": p["scores"]["total_vp"],
            "yield_vp": p["scores"]["yield_vp"],
            "diversity_vp": p["scores"]["diversity_vp"],
            "chain_vp": p["scores"]["chain_vp"],
            "network_vp": p["scores"]["network_vp"],
            "avg_runtime_ms": sum(rts) / max(1, len(rts)),
            "avg_nodes": sum(nds) / max(1, len(nds)),
        }

    return {
        "winner_algo": winner["player_type"],
        "algo_summary": algo_summary,
    }


def run_batch_benchmark(
    num_games: int = 100, hyperparams: Optional[Dict[str, Dict[str, Any]]] = None
) -> Dict[str, Any]:
    hyperparams = hyperparams or {}
    algos = ["GREEDY", "DP_KNAPSACK", "DIJKSTRA", "ALPHA_BETA"]
    agg: Dict[str, Dict[str, Any]] = {
        a: {
            "algorithm": a,
            "wins": 0,
            "total_vp_sum": 0.0,
            "yield_vp_sum": 0.0,
            "diversity_vp_sum": 0.0,
            "chain_vp_sum": 0.0,
            "network_vp_sum": 0.0,
            "runtime_ms_sum": 0.0,
            "nodes_sum": 0.0,
        }
        for a in algos
    }

    with ThreadPoolExecutor(max_workers=8) as pool:
        futures = [
            pool.submit(_simulate_single_match, idx, hyperparams)
            for idx in range(num_games)
        ]
        for fut in futures:
            res = fut.result()
            agg[res["winner_algo"]]["wins"] += 1
            for a in algos:
                s = res["algo_summary"][a]
                agg[a]["total_vp_sum"] += s["total_vp"]
                agg[a]["yield_vp_sum"] += s["yield_vp"]
                agg[a]["diversity_vp_sum"] += s["diversity_vp"]
                agg[a]["chain_vp_sum"] += s["chain_vp"]
                agg[a]["network_vp_sum"] += s["network_vp"]
                agg[a]["runtime_ms_sum"] += s["avg_runtime_ms"]
                agg[a]["nodes_sum"] += s["avg_nodes"]

    summary_list: List[Dict[str, Any]] = []
    for a in algos:
        d = agg[a]
        summary_list.append(
            {
                "algorithm": a,
                "wins": d["wins"],
                "win_rate_pct": round(100.0 * d["wins"] / num_games, 2),
                "avg_total_vp": round(d["total_vp_sum"] / num_games, 2),
                "avg_yield_vp": round(d["yield_vp_sum"] / num_games, 2),
                "avg_diversity_vp": round(d["diversity_vp_sum"] / num_games, 2),
                "avg_chain_vp": round(d["chain_vp_sum"] / num_games, 2),
                "avg_network_vp": round(d["network_vp_sum"] / num_games, 2),
                "avg_runtime_ms": round(d["runtime_ms_sum"] / num_games, 4),
                "avg_nodes_explored": round(d["nodes_sum"] / num_games, 1),
            }
        )

    return {
        "num_games": num_games,
        "algorithms": summary_list,
    }
