import React, { useState } from "react";
import { Eye, Flame, Route, Share2, ShieldAlert } from "lucide-react";
import { AITraceEntry, GameState } from "../types/game";

interface Props {
  children?: React.ReactNode;
  state: GameState;
  buildMode: "NONE" | "OUTPOST" | "LINK" | "TOLL";
  selectedTrace: AITraceEntry | null;
  onClickVertex: (vid: number) => void;
  onClickEdge: (eid: number) => void;
}

const TERRAIN_COLORS: Record<string, string> = {
  FOREST: "#065f46",
  PASTURE: "#3f6212",
  FIELDS: "#92400e",
  HILLS: "#9a3412",
  MOUNTAINS: "#334155",
  WASTELAND: "#1e1b4b",
};

const PLAYER_COLORS = ["#22d3ee", "#f59e0b", "#10b981", "#f43f5e"];

export const HexBoardSVG: React.FC<Props> = ({
  state,
  buildMode,
  selectedTrace,
  onClickVertex,
  onClickEdge,
  children,
}) => {
  const [xrayPipHeatmap, setXrayPipHeatmap] = useState(false);
  const [xrayDijkstra, setXrayDijkstra] = useState(true);
  const [xrayLongestChain, setXrayLongestChain] = useState(true);
  const [colorblindMode, setColorblindMode] = useState(false);

  const SCALE = 58;
  const toSvg = (x: number, y: number) => ({
    sx: x * SCALE,
    sy: y * SCALE,
  });

  const vertexMap = new Map(state.board.vertices.map((v) => [v.id, v]));

  // Extract Dijkstra shortest-path edges from active/selected AI trace
  const dijkstraEdges = new Set<number>(
    selectedTrace?.decision_trace?.shortest_path_edges || []
  );

  // Extract all players' longest supply chain edges
  const longestChainEdgeOwners = new Map<number, number>();
  state.players.forEach((p) => {
    p.longest_road_edges.forEach((eid) => longestChainEdgeOwners.set(eid, p.id));
  });

  return (
    <div className="relative flex flex-col h-full rounded-2xl border border-cyan-500/20 bg-slate-900/60 backdrop-blur-md p-4">
      {/* X-Ray Algorithm Vision Toolbar */}
      <div className="flex flex-wrap items-center justify-between gap-2 mb-3 pb-2 border-b border-slate-800">
        <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-cyan-400">
          <Eye className="w-4 h-4" />
          <span>X-Ray Algorithm Vision</span>
        </div>

        <div className="flex flex-wrap gap-1.5 text-xs">
          <button
            onClick={() => setXrayPipHeatmap(!xrayPipHeatmap)}
            className={`px-2.5 py-1 rounded-lg border transition flex items-center gap-1 ${
              xrayPipHeatmap
                ? "bg-amber-500/20 border-amber-400 text-amber-300"
                : "bg-slate-800/70 border-slate-700 text-slate-400"
            }`}
          >
            <Flame className="w-3.5 h-3.5" /> Pip Heatmap
          </button>

          <button
            onClick={() => setXrayDijkstra(!xrayDijkstra)}
            className={`px-2.5 py-1 rounded-lg border transition flex items-center gap-1 ${
              xrayDijkstra
                ? "bg-cyan-500/20 border-cyan-400 text-cyan-300"
                : "bg-slate-800/70 border-slate-700 text-slate-400"
            }`}
          >
            <Route className="w-3.5 h-3.5" /> Dijkstra Lasers
          </button>

          <button
            onClick={() => setXrayLongestChain(!xrayLongestChain)}
            className={`px-2.5 py-1 rounded-lg border transition flex items-center gap-1 ${
              xrayLongestChain
                ? "bg-emerald-500/20 border-emerald-400 text-emerald-300"
                : "bg-slate-800/70 border-slate-700 text-slate-400"
            }`}
          >
            <Share2 className="w-3.5 h-3.5" /> DFS Longest Chain
          </button>

          <button
            onClick={() => setColorblindMode(!colorblindMode)}
            className={`px-2.5 py-1 rounded-lg border transition ${
              colorblindMode
                ? "bg-purple-500/20 border-purple-400 text-purple-300"
                : "bg-slate-800/70 border-slate-700 text-slate-400"
            }`}
          >
            A11y Patterns
          </button>
        </div>
      </div>

      {/* Main SVG Hex Canvas */}
      <div className="flex-1 flex items-center justify-center overflow-hidden">
        <svg viewBox="-290 -275 580 550" className="w-full h-full max-h-[540px] select-none">
          <defs>
            <filter id="neonGlow" x="-40%" y="-40%" width="180%" height="180%">
              <feGaussianBlur stdDeviation="4" result="blur" />
              <feMerge>
                <feMergeNode in="blur" />
                <feMergeNode in="SourceGraphic" />
              </feMerge>
            </filter>
          </defs>

          {/* 1. Hexagonal Terrain Tiles */}
          {state.board.hexes.map((hex) => {
            const pts = hex.vertex_ids
              .map((vid) => {
                const v = vertexMap.get(vid)!;
                const { sx, sy } = toSvg(v.x, v.y);
                return `${sx},${sy}`;
              })
              .join(" ");

            const cx =
              hex.vertex_ids.reduce((acc, vid) => acc + toSvg(vertexMap.get(vid)!.x, 0).sx, 0) / 6;
            const cy =
              hex.vertex_ids.reduce((acc, vid) => acc + toSvg(0, vertexMap.get(vid)!.y).sy, 0) / 6;

            const fillColor = xrayPipHeatmap
              ? `rgba(245, 158, 11, ${0.12 + hex.effective_pips * 0.16})`
              : TERRAIN_COLORS[hex.terrain] || "#1e293b";

            return (
              <g key={hex.id}>
                <polygon
                  points={pts}
                  fill={fillColor}
                  stroke="#0f172a"
                  strokeWidth={3}
                  className="transition-colors duration-300"
                />
                {/* Terrain / Resource Label */}
                <text
                  x={cx}
                  y={cy - 14}
                  textAnchor="middle"
                  className="fill-slate-200/80 text-[8px] font-bold tracking-wider"
                >
                  {colorblindMode ? `[${hex.resource.slice(0, 2)}]` : hex.resource}
                </text>

                {/* Dice Number Token */}
                {hex.dice_number > 0 && (
                  <g>
                    <circle
                      cx={cx}
                      cy={cy + 6}
                      r={14}
                      fill={hex.has_saboteur ? "#7f1d1d" : "#090D16"}
                      stroke={hex.dice_number === 6 || hex.dice_number === 8 ? "#f43f5e" : "#38bdf8"}
                      strokeWidth={1.8}
                    />
                    <text
                      x={cx}
                      y={cy + 10}
                      textAnchor="middle"
                      className={`text-[11px] font-extrabold ${
                        hex.dice_number === 6 || hex.dice_number === 8
                          ? "fill-rose-400"
                          : "fill-slate-100"
                      }`}
                    >
                      {hex.has_saboteur ? "SAB" : hex.dice_number}
                    </text>
                  </g>
                )}
              </g>
            );
          })}

          {/* 2. Graph Edges (Links, Tolls, Storm Blockades, Dijkstra Lasers) */}
          {state.board.edges.map((edge) => {
            const v1 = vertexMap.get(edge.v1)!;
            const v2 = vertexMap.get(edge.v2)!;
            const p1 = toSvg(v1.x, v1.y);
            const p2 = toSvg(v2.x, v2.y);

            const isValidLink =
              buildMode === "LINK" && state.valid_link_edges.includes(edge.id);
            const isValidToll =
              buildMode === "TOLL" &&
              edge.owner_id === null &&
              edge.toll_owner_id === null &&
              !edge.is_blocked;
            const isDijkstraLaser = xrayDijkstra && dijkstraEdges.has(edge.id);
            const isChainEdge = xrayLongestChain && longestChainEdgeOwners.has(edge.id);

            let stroke = "#334155";
            let strokeWidth = 3;
            let dashArray = "";

            if (edge.is_blocked) {
              stroke = "#ef4444";
              strokeWidth = 5;
              dashArray = "4 3";
            } else if (edge.owner_id !== null) {
              stroke = PLAYER_COLORS[edge.owner_id];
              strokeWidth = isChainEdge ? 7 : 5;
            } else if (isDijkstraLaser) {
              stroke = "#22d3ee";
              strokeWidth = 5;
              dashArray = "6 3";
            } else if (isValidLink || isValidToll) {
              stroke = "#34d399";
              strokeWidth = 5;
              dashArray = "4 2";
            }

            return (
              <g
                key={edge.id}
                onClick={() => (isValidLink || isValidToll) && onClickEdge(edge.id)}
                className={isValidLink || isValidToll ? "cursor-pointer" : ""}
              >
                <line
                  x1={p1.sx}
                  y1={p1.sy}
                  x2={p2.sx}
                  y2={p2.sy}
                  stroke={stroke}
                  strokeWidth={strokeWidth}
                  strokeDasharray={dashArray}
                  strokeLinecap="round"
                  filter={isDijkstraLaser || isChainEdge ? "url(#neonGlow)" : undefined}
                />
                {edge.toll_owner_id !== null && (
                  <circle
                    cx={(p1.sx + p2.sx) / 2}
                    cy={(p1.sy + p2.sy) / 2}
                    r={6}
                    fill="#f59e0b"
                    stroke="#090D16"
                    strokeWidth={1.5}
                  />
                )}
              </g>
            );
          })}

          {/* 3. Graph Vertices (Outposts & Glowing Valid Independent Set Nodes) */}
          {state.board.vertices.map((v) => {
            const { sx, sy } = toSvg(v.x, v.y);
            const isValidOutpost =
              buildMode === "OUTPOST" && state.valid_outpost_vertices.includes(v.id);

            if (v.owner_id !== null) {
              return (
                <g key={v.id}>
                  <circle
                    cx={sx}
                    cy={sy}
                    r={10}
                                        fill={PLAYER_COLORS[v.owner_id]}
                    stroke="#090D16"
                    strokeWidth={2.5}
                    filter="url(#neonGlow)"
                  />
                  <text
                    x={sx}
                    y={sy + 3}
                    textAnchor="middle"
                    className="fill-slate-950 text-[8px] font-black"
                  >
                    P{v.owner_id + 1}
                  </text>
                </g>
              );
            }

            if (isValidOutpost) {
              return (
                <circle
                  key={v.id}
                  cx={sx}
                  cy={sy}
                  r={8}
                  fill="#10b981"
                  stroke="#ecfdf5"
                  strokeWidth={2}
                  filter="url(#neonGlow)"
                  className="cursor-pointer animate-pulse"
                  onClick={() => onClickVertex(v.id)}
                />
              );
            }

            return (
              <circle
                key={v.id}
                cx={sx}
                cy={sy}
                r={3}
                fill="#475569"
                opacity={0.6}
              />
            );
          })}
          {children}
        </svg>
      </div>

      {/* Bottom Status Bar */}
      <div className="mt-2 pt-2 border-t border-slate-800 flex flex-wrap items-center justify-between text-xs text-slate-400">
        <span>
          Seed: <strong className="font-mono text-cyan-300">{state.seed}</strong>
        </span>
        {state.active_event !== "NONE" && (
          <span className="flex items-center gap-1 text-amber-300 font-semibold">
            <ShieldAlert className="w-3.5 h-3.5" /> {state.active_event}
          </span>
        )}
        <span>19 Hexes · 54 Vertices · 72 Edges</span>
      </div>
    </div>
  );
};

