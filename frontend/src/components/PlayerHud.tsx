import React from "react";
import { Brain, Coins, Dice5, Hammer, Link, ShieldCheck, Zap } from "lucide-react";
import { GameState } from "../types/game";

interface Props {
  state: GameState;
  buildMode: "NONE" | "OUTPOST" | "LINK" | "TOLL";
  setBuildMode: (mode: "NONE" | "OUTPOST" | "LINK" | "TOLL") => void;
  onAction: (payload: Record<string, any>) => void;
  onAskOracle: () => Promise<unknown[]>;
}

export const PlayerHud: React.FC<Props> = ({ state, buildMode, setBuildMode, onAction, onAskOracle }) => {
  const active = state.players.find((player) => player.id === state.active_pid) ?? state.players[0];

  if (!active) return null;

  const toggleBuildMode = (mode: "OUTPOST" | "LINK" | "TOLL") => {
    setBuildMode(buildMode === mode ? "NONE" : mode);
  };

  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-4 space-y-4">
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="text-[10px] uppercase tracking-[0.2em] text-slate-500">Active Player</p>
          <h2 className="mt-1 text-lg font-black text-white">{active.name}</h2>
          <p className="text-xs text-cyan-400">{active.player_type.replace("_", " ")}</p>
        </div>
        <div className="rounded-xl border border-cyan-400/30 bg-cyan-400/10 px-3 py-2 text-right">
          <p className="text-[10px] text-slate-400">TOTAL VP</p>
          <p className="text-xl font-black text-cyan-300">{active.scores.total_vp}</p>
        </div>
      </div>

      <div className="grid grid-cols-4 gap-2">
        {([
          ["Yield", active.scores.yield_vp],
          ["Diversity", active.scores.diversity_vp],
          ["Chain", active.scores.chain_vp],
          ["Network", active.scores.network_vp],
        ] as const).map(([label, value]) => (
          <div key={label} className="rounded-lg border border-slate-800 bg-slate-950/60 px-2 py-2 text-center">
            <p className="text-[9px] uppercase text-slate-500">{label}</p>
            <p className="mt-0.5 text-sm font-bold text-slate-200">{value}</p>
          </div>
        ))}
      </div>

      <div className="grid grid-cols-2 gap-2 text-xs">
        {Object.entries(active.hand).map(([resource, count]) => (
          <div key={resource} className="flex items-center justify-between rounded-lg bg-slate-950/50 px-3 py-2">
            <span className="text-slate-400">{resource}</span>
            <span className="font-bold text-slate-100">{count}</span>
          </div>
        ))}
      </div>

      <div className="grid grid-cols-2 gap-2">
        <button
          onClick={() => onAction({ action: "ROLL_DICE", player_id: active.id })}
          disabled={state.phase !== "ROLL"}
          className="rounded-lg border border-amber-400/40 bg-amber-400/10 px-3 py-2 text-xs font-bold text-amber-300 disabled:cursor-not-allowed disabled:opacity-40 flex items-center justify-center gap-1.5"
        >
          <Dice5 className="h-4 w-4" /> Roll Dice
        </button>
        <button
          onClick={() => void onAskOracle()}
          className="rounded-lg border border-purple-400/40 bg-purple-400/10 px-3 py-2 text-xs font-bold text-purple-300 flex items-center justify-center gap-1.5"
        >
          <Brain className="h-4 w-4" /> Ask Oracle
        </button>
        <button
          onClick={() => toggleBuildMode("OUTPOST")}
          className={`rounded-lg border px-3 py-2 text-xs font-bold flex items-center justify-center gap-1.5 ${buildMode === "OUTPOST" ? "border-cyan-300 bg-cyan-400 text-slate-950" : "border-slate-700 bg-slate-800 text-slate-300"}`}
        >
          <Hammer className="h-4 w-4" /> Outpost
        </button>
        <button
          onClick={() => toggleBuildMode("LINK")}
          className={`rounded-lg border px-3 py-2 text-xs font-bold flex items-center justify-center gap-1.5 ${buildMode === "LINK" ? "border-emerald-300 bg-emerald-400 text-slate-950" : "border-slate-700 bg-slate-800 text-slate-300"}`}
        >
          <Link className="h-4 w-4" /> Link
        </button>
        <button
          onClick={() => toggleBuildMode("TOLL")}
          className={`col-span-2 rounded-lg border px-3 py-2 text-xs font-bold flex items-center justify-center gap-1.5 ${buildMode === "TOLL" ? "border-amber-300 bg-amber-400 text-slate-950" : "border-slate-700 bg-slate-800 text-slate-300"}`}
        >
          <Coins className="h-4 w-4" /> Place Toll
        </button>
      </div>

      <div className="grid grid-cols-3 gap-2 text-[10px] text-slate-400">
        <span className="flex items-center gap-1"><ShieldCheck className="h-3.5 w-3.5" /> Round {state.round_num}/{state.total_rounds}</span>
        <span className="flex items-center gap-1"><Zap className="h-3.5 w-3.5" /> {state.phase}</span>
        <span className="text-right">Seed {state.seed}</span>
      </div>
    </div>
  );
};
