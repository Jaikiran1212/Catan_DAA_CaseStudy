import React, { useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Download, Play, Sliders } from "lucide-react";
import { BenchmarkAlgoStat } from "../types/game";

const API_BASE = "https://10513km5-8000.inc1.devtunnels.ms";

export const BenchmarkLab: React.FC = () => {
  const [results, setResults] = useState<BenchmarkAlgoStat[]>([]);
  const [gamesCount, setGamesCount] = useState<number>(0);
  const [running, setRunning] = useState(false);

  // Algorithmic Duel Hyperparameter Tuner
  const [diversityWeight, setDiversityWeight] = useState(3.5);
  const [alphaBetaDepth, setAlphaBetaDepth] = useState(2);

  const runSimulation = async (numGames: number) => {
    setRunning(true);
    try {
      const res = await fetch(`${API_BASE}/api/benchmark/run`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          num_games: numGames,
          hyperparams: {
            GREEDY: { diversity_weight: diversityWeight },
            DP_KNAPSACK: { diversity_weight: diversityWeight },
            DIJKSTRA: { diversity_weight: diversityWeight },
            ALPHA_BETA: { lookahead_depth: alphaBetaDepth },
          },
        }),
      });
      const data = await res.json();
      setResults(data.algorithms || []);
      setGamesCount(data.num_games || numGames);
    } finally {
      setRunning(false);
    }
  };

  const exportCsvReport = () => {
    if (!results.length) return;
    const headers = [
      "Algorithm",
      "Wins",
      "WinRatePct",
      "AvgTotalVP",
      "AvgYieldVP",
      "AvgDiversityVP",
      "AvgChainVP",
      "AvgNetworkVP",
      "AvgRuntimeMs",
      "AvgNodesExplored",
    ];
    const rows = results.map((r) =>
      [
        r.algorithm,
        r.wins,
        r.win_rate_pct,
        r.avg_total_vp,
        r.avg_yield_vp,
        r.avg_diversity_vp,
        r.avg_chain_vp,
        r.avg_network_vp,
        r.avg_runtime_ms,
        r.avg_nodes_explored,
      ].join(",")
    );
    const csv = [headers.join(","), ...rows].join("\n");
    const blob = new Blob([csv], { type: "text/csv" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `hexdominion_viva_benchmark_${gamesCount}_games.csv`;
    a.click();
  };

  return (
    <div className="space-y-4">
      {/* Control & Hyperparameter Tuner Bar */}
      <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-4 flex flex-wrap items-center justify-between gap-4">
        <div className="flex flex-wrap items-center gap-4">
          <div className="flex items-center gap-2 text-xs text-slate-300">
            <Sliders className="w-4 h-4 text-cyan-400" />
            <span>
              Greedy Diversity Weight: <strong className="text-cyan-300">{diversityWeight.toFixed(1)}</strong>
            </span>
            <input
              type="range"
              min={1.0}
              max={8.0}
              step={0.5}
              value={diversityWeight}
              onChange={(e) => setDiversityWeight(parseFloat(e.target.value))}
              className="accent-cyan-400"
            />
          </div>

          <div className="flex items-center gap-2 text-xs text-slate-300">
            <span>
              Alpha-Beta Depth: <strong className="text-amber-300">{alphaBetaDepth} plies</strong>
            </span>
            <input
              type="range"
              min={1}
              max={3}
              step={1}
              value={alphaBetaDepth}
              onChange={(e) => setAlphaBetaDepth(parseInt(e.target.value, 10))}
              className="accent-amber-400"
            />
          </div>
        </div>

        <div className="flex items-center gap-2">
          {[50, 250, 1000].map((n) => (
            <button
              key={n}
              disabled={running}
              onClick={() => runSimulation(n)}
              className="px-3 py-1.5 rounded-lg bg-cyan-500 hover:bg-cyan-400 disabled:opacity-50 text-slate-950 font-bold text-xs flex items-center gap-1.5 transition"
            >
              <Play className="w-3.5 h-3.5" /> Run {n} Games
            </button>
          ))}

          <button
            onClick={exportCsvReport}
            disabled={!results.length}
            className="px-3 py-1.5 rounded-lg bg-emerald-500/20 hover:bg-emerald-500/30 border border-emerald-400/50 disabled:opacity-40 text-emerald-300 font-semibold text-xs flex items-center gap-1.5 transition"
          >
            <Download className="w-3.5 h-3.5" /> Export Viva CSV
          </button>
        </div>
      </div>

      {/* Charts Grid */}
      {results.length > 0 ? (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
          <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-4 h-80">
            <h3 className="text-xs font-bold uppercase tracking-wider text-cyan-300 mb-3">
              Win Rate (%) & Avg Total VP ({gamesCount} Games)
            </h3>
            <ResponsiveContainer width="100%" height="88%">
              <BarChart data={results}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis dataKey="algorithm" stroke="#94a3b8" fontSize={11} />
                <YAxis stroke="#94a3b8" fontSize={11} />
                <Tooltip contentStyle={{ backgroundColor: "#090D16", borderColor: "#334155" }} />
                <Legend />
                <Bar dataKey="win_rate_pct" name="Win Rate %" fill="#22d3ee" radius={[4, 4, 0, 0]} />
                <Bar dataKey="avg_total_vp" name="Avg Total VP" fill="#f59e0b" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>

          <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-4 h-80">
            <h3 className="text-xs font-bold uppercase tracking-wider text-emerald-300 mb-3">
              Empirical Runtime (ms) vs. States Explored
            </h3>
            <ResponsiveContainer width="100%" height="88%">
              <LineChart data={results}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis dataKey="algorithm" stroke="#94a3b8" fontSize={11} />
                <YAxis stroke="#94a3b8" fontSize={11} />
                <Tooltip contentStyle={{ backgroundColor: "#090D16", borderColor: "#334155" }} />
                <Legend />
                <Line
                  type="monotone"
                  dataKey="avg_runtime_ms"
                  name="Empirical Runtime (ms)"
                  stroke="#10b981"
                  strokeWidth={2.5}
                />
                <Line
                  type="monotone"
                  dataKey="avg_nodes_explored"
                  name="States Explored"
                  stroke="#a855f7"
                  strokeWidth={2.5}
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>
      ) : (
        <div className="rounded-2xl border border-slate-800 bg-slate-900/50 p-12 text-center text-sm text-slate-400">
          {running
            ? "Simulating multi-threaded AI matches..."
            : "Click 'Run 50 Games', 'Run 250 Games', or 'Run 1000 Games' to generate empirical Big-O benchmarks."}
        </div>
      )}
    </div>
  );
};
