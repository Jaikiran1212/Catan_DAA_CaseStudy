import React from "react";
import { Activity, Brain, Clock3, Cpu, ScanSearch } from "lucide-react";
import { AITraceEntry } from "../types/game";

interface Props {
  traces: AITraceEntry[];
  logs: string[];
  selectedTrace: AITraceEntry | null;
  onSelectTrace: (trace: AITraceEntry) => void;
}

export const BrainInspector: React.FC<Props> = ({ traces, logs, selectedTrace, onSelectTrace }) => {
  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-4 space-y-3">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2 text-xs font-bold uppercase tracking-wider text-purple-300">
          <Brain className="h-4 w-4" /> Algorithm Brain Inspector
        </div>
        <span className="rounded-full border border-slate-700 px-2 py-1 text-[10px] text-slate-400">
          {traces.length} traces
        </span>
      </div>

      {traces.length > 0 ? (
        <div className="grid grid-cols-1 gap-2">
          {traces.slice(-6).reverse().map((trace, index) => (
            <button
              key={`${trace.round ?? "round"}-${trace.player_id ?? index}-${index}`}
              onClick={() => onSelectTrace(trace)}
              className={`rounded-xl border p-3 text-left transition ${selectedTrace === trace ? "border-purple-400/70 bg-purple-400/10" : "border-slate-800 bg-slate-950/50 hover:border-slate-600"}`}
            >
              <div className="flex items-center justify-between gap-2">
                <span className="text-xs font-bold text-slate-200">{trace.bot_name}</span>
                <span className="rounded-md bg-cyan-400/10 px-2 py-0.5 text-[10px] text-cyan-300">{trace.big_o}</span>
              </div>
              <p className="mt-1 text-[10px] text-slate-500">{trace.algorithm_tag}</p>
              <div className="mt-2 grid grid-cols-3 gap-2 text-[10px] text-slate-400">
                <span className="flex items-center gap-1"><Clock3 className="h-3 w-3" /> {trace.runtime_ms.toFixed(2)} ms</span>
                <span className="flex items-center gap-1"><Cpu className="h-3 w-3" /> {trace.nodes_explored} nodes</span>
                <span className="flex items-center gap-1"><ScanSearch className="h-3 w-3" /> +{trace.predicted_vp_gain} VP</span>
              </div>
            </button>
          ))}
        </div>
      ) : (
        <div className="rounded-xl border border-dashed border-slate-800 py-8 text-center text-xs text-slate-500">
          <Activity className="mx-auto mb-2 h-5 w-5 opacity-60" />
          No AI decisions recorded yet
        </div>
      )}

      {selectedTrace && (
        <pre className="max-h-32 overflow-auto rounded-xl border border-slate-800 bg-slate-950 p-3 text-[10px] leading-relaxed text-slate-400">
          {JSON.stringify(selectedTrace.decision_trace, null, 2)}
        </pre>
      )}

      {logs.length > 0 && (
        <div className="max-h-24 overflow-auto border-t border-slate-800 pt-3 text-[10px] text-slate-500">
          {logs.slice(-5).reverse().map((log, index) => <p key={index}>{log}</p>)}
        </div>
      )}
    </div>
  );
};
