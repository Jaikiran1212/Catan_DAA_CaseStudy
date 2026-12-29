from backend.core.constants import HIGH_PIP_NUMBERS
from backend.core.graph_board import BoardGraph
from backend.core.rules_engine import RulesEngine


def test_planar_hex_topology_counts():
    board = BoardGraph(seed="ALGO26")
    assert len(board.hexes) == 19
    assert len(board.vertices) == 54
    assert len(board.edges) == 72


def test_backtracking_no_adjacent_high_pips():
    for seed in ["SEED01", "SEED02", "VIVA99", "KNIGHT"]:
        board = BoardGraph(seed=seed)
        for h in board.hexes.values():
            if h.dice_number in HIGH_PIP_NUMBERS:
                for nb in h.neighbor_hex_ids:
                    assert board.hexes[nb].dice_number not in HIGH_PIP_NUMBERS


def test_dfs_figure_eight_loop_no_edge_reuse():
    board = BoardGraph(seed="LOOP08")
    rules = RulesEngine(board)
    for eid in board.edges:
        if eid < 10:
            board.edges[eid].owner_id = 0
    length, edge_path = rules.compute_longest_road(0)
    assert length == len(edge_path)
    assert len(set(edge_path)) == len(edge_path)
