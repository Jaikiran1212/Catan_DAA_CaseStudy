export type ResourceType = "WOOD" | "WOOL" | "GRAIN" | "BRICK" | "ORE" | "NONE";
export type PlayerAlgoType = "HUMAN" | "GREEDY" | "DP_KNAPSACK" | "DIJKSTRA" | "ALPHA_BETA";

export interface HexNode {
  id: number;
  q: number;
  r: number;
  terrain: string;
  resource: ResourceType;
  dice_number: number;
  effective_pips: number;
  has_saboteur: boolean;
  vertex_ids: number[];
}

export interface VertexNode {
  id: number;
  x: number;
  y: number;
  owner_id: number | null;
  adjacent_hex_ids: number[];
}

export interface EdgeNode {
  id: number;
  v1: number;
  v2: number;
  owner_id: number | null;
  toll_owner_id: number | null;
  is_blocked: boolean;
}

export interface PlayerScores {
  yield_vp: number;
  diversity_vp: number;
  chain_vp: number;
  network_vp: number;
  total_vp: number;
}

export interface PlayerState {
  id: number;
  name: string;
  player_type: PlayerAlgoType;
  hand: Record<ResourceType, number>;
  scores: PlayerScores;
  longest_road_edges: number[];
}

export interface AITraceEntry {
  round?: number;
  player_id?: number;
  player_name?: string;
  algo_key?: string;
  bot_name: string;
  algorithm_tag: string;
  big_o: string;
  actions: Record<string, any>[];
  runtime_ms: number;
  nodes_explored: number;
  predicted_vp_gain: number;
  decision_trace: Record<string, any>;
}

export interface GameState {
  room_id: string;
  seed: string;
  round_num: number;
  total_rounds: number;
  active_pid: number;
  phase: "ROLL" | "ACTION" | "GAME_OVER";
  last_roll: number | null;
  active_event: string;
  event_target_resource: string | null;
  valid_outpost_vertices: number[];
  valid_link_edges: number[];
  board: {
    hexes: HexNode[];
    vertices: VertexNode[];
    edges: EdgeNode[];
  };
  players: PlayerState[];
  logs: string[];
  ai_traces: AITraceEntry[];
  history_count?: number;
}

export interface BenchmarkAlgoStat {
  algorithm: string;
  wins: number;
  win_rate_pct: number;
  avg_total_vp: number;
  avg_yield_vp: number;
  avg_diversity_vp: number;
  avg_chain_vp: number;
  avg_network_vp: number;
  avg_runtime_ms: number;
  avg_nodes_explored: number;
}

// Zero-asset procedural Web Audio API sound FX
export function playSynthSFX(type: "dice" | "build" | "event"): void {
  try {
    const ctx = new (window.AudioContext || (window as any).webkitAudioContext)();
    const osc = ctx.createOscillator();
    const gain = ctx.createGain();
    osc.connect(gain);
    gain.connect(ctx.destination);

    if (type === "dice") {
      osc.type = "triangle";
      osc.frequency.setValueAtTime(320, ctx.currentTime);
      osc.frequency.exponentialRampToValueAtTime(640, ctx.currentTime + 0.12);
    } else if (type === "build") {
      osc.type = "sine";
      osc.frequency.setValueAtTime(440, ctx.currentTime);
      osc.frequency.exponentialRampToValueAtTime(880, ctx.currentTime + 0.18);
    } else {
      osc.type = "sawtooth";
      osc.frequency.setValueAtTime(180, ctx.currentTime);
      osc.frequency.linearRampToValueAtTime(110, ctx.currentTime + 0.3);
    }
    gain.gain.setValueAtTime(0.08, ctx.currentTime);
    gain.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + 0.3);
    osc.start();
    osc.stop(ctx.currentTime + 0.3);
  } catch {
    // Ignore autoplay restrictions before first click
  }
}
