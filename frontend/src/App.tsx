import React, { useEffect, useRef, useState } from "react";
import {
  BarChart3,
  BookOpen,
  Compass,
  Hexagon,
  History,
  PlusCircle,
  Zap,
} from "lucide-react";
import { Replay } from "./Replay";
import { BenchmarkLab } from "./components/BenchmarkLab";
import { BrainInspector } from "./components/BrainInspector";
import { HexBoardSVG } from "./components/HexBoardSVG";
import { PlayerHud } from "./components/PlayerHud";
import { AITraceEntry, GameState, playSynthSFX } from "./types/game";

const API_BASE = "http://localhost:8000";
const WS_BASE = "ws://localhost:8000";

export default function App() {
  const [view, setView] = useState<"ARENA" | "BENCHMARK" | "LOBBY">("ARENA");
  const [gameState, setGameState] = useState<GameState | null>(null);
  const [buildMode, setBuildMode] = useState<"NONE" | "OUTPOST" | "LINK" | "TOLL">("NONE");
  const [selectedTrace, setSelectedTrace] = useState<AITraceEntry | null>(null);
  const [toast, setToast] = useState<string | null>(null);
  const [showReplay, setShowReplay] = useState(false);
  const [rulebookOpen, setRulebookOpen] = useState(false);

  // Lobby inputs
  const [customSeed, setCustomSeed] = useState("");
  const [joinCode, setJoinCode] = useState("");
  const wsRef = useRef<WebSocket | null>(null);

  const showToast = (msg: string) => {
    setToast(msg);
    setTimeout(() => setToast(null), 3500);
  };

  const connectRoomWebSocket = (roomId: string) => {
    if (wsRef.current) wsRef.current.close();
    const ws = new WebSocket(`${WS_BASE}/ws/game/${roomId}`);
    ws.onmessage = (ev) => {
      const msg = JSON.parse(ev.data);
      if (msg.type === "STATE_UPDATE") {
        setGameState(msg.state);
      } else if (msg.type === "ERROR") {
        showToast(msg.message);
      }
    };
    wsRef.current = ws;
  };

  const createNewRoom = async (preset: string = "STANDARD", seedOverride?: string) => {
    const res = await fetch(`${API_BASE}/api/rooms/create`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        seed: seedOverride || customSeed || null,
        preset,
      }),
    });
    const data = await res.json();
    setGameState(data.state);
    setBuildMode("NONE");
    connectRoomWebSocket(data.room_id);
    setView("ARENA");
  };

  useEffect(() => {
    createNewRoom("STANDARD");
    return () => wsRef.current?.close();
  }, []);

  const sendWSAction = (payload: Record<string, any>) => {
    if (!wsRef.current || wsRef.current.readyState !== WebSocket.OPEN) return;
    if (payload.action === "ROLL_DICE") playSynthSFX("dice");
    if (payload.action?.startsWith("BUILD") || payload.action === "PLACE_TOLL") {
      playSynthSFX("build");
    }
    wsRef.current.send(JSON.stringify(payload));
  };

  const handleAskOracle = async (): Promise<AITraceEntry[]> => {
    if (!gameState) return [];
    const res = await fetch(
      `${API_BASE}/api/game/${gameState.room_id}/oracle?player_id=${gameState.active_pid}`,
      { method: "POST" }
    );
    const data = await res.json();
    return data.recommendations || [];
  };

  return (
    <div className="min-h-screen bg-[#090D16] text-slate-100 flex flex-col">
      {/* Top Navigation & Viva Control Bar */}
      <header className="border-b border-slate-800/90 bg-slate-950/80 backdrop-blur-md px-5 py-3 flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2.5">
          <div className="p-2 rounded-xl bg-cyan-500/10 border border-cyan-400/40 text-cyan-400">
            <Hexagon className="w-5 h-5" />
          </div>
          <div>
            <h1 className="text-base font-black tracking-tight text-white">
              HEXDOMINION <span className="text-cyan-400">PRO</span>
            </h1>
            <p className="text-[11px] text-slate-400">
              Interactive DAA Strategy Game & Algorithm Observatory
            </p>
          </div>
        </div>

        {/* View Switcher */}
        <nav className="flex items-center gap-1.5 bg-slate-900 p-1 rounded-xl border border-slate-800 text-xs">
          <button
            onClick={() => setView("ARENA")}
            className={`px-3 py-1.5 rounded-lg font-semibold flex items-center gap-1.5 transition ${
              view === "ARENA" ? "bg-cyan-500 text-slate-950" : "text-slate-400 hover:text-white"
            }`}
          >
            <Hexagon className="w-3.5 h-3.5" /> Game Arena
          </button>
          <button
            onClick={() => setView("BENCHMARK")}
            className={`px-3 py-1.5 rounded-lg font-semibold flex items-center gap-1.5 transition ${
              view === "BENCHMARK"
                ? "bg-cyan-500 text-slate-950"
                : "text-slate-400 hover:text-white"
            }`}
          >
            <BarChart3 className="w-3.5 h-3.5" /> Complexity Lab
          </button>
          <button
            onClick={() => setView("LOBBY")}
            className={`px-3 py-1.5 rounded-lg font-semibold flex items-center gap-1.5 transition ${
              view === "LOBBY" ? "bg-cyan-500 text-slate-950" : "text-slate-400 hover:text-white"
            }`}
          >
            <Compass className="w-3.5 h-3.5" /> Lobby & Seeds
          </button>
        </nav>

        {/* 1-Click Viva Demo Presets & Rulebook */}
        <div className="flex items-center gap-2 text-xs">
          <select
            aria-label="Demo State Presets"
            onChange={(e) => {
              if (e.target.value) {
                playSynthSFX("event");
                createNewRoom(e.target.value);
              }
            }}
            defaultValue=""
            className="bg-slate-900 border border-amber-500/40 text-amber-300 rounded-lg px-2.5 py-1.5 font-semibold"
          >
            <option value="" disabled>
              ⚡ Viva Demo Presets
            </option>
            <option value="STANDARD">Round 1: Fresh Snake Draft</option>
            <option value="STORM_CRISIS">Round 5: Storm Blockade Crisis</option>
            <option value="FINAL_TIEBREAKER">Round 10: Final Tie-Breaker</option>
          </select>

          <button disabled={!gameState} onClick={() => setShowReplay(true)}
            className="rounded-lg bg-teal-700 px-3 py-1.5 text-white">
            Visualize backtracking
          </button>
          <button
            onClick={() => setRulebookOpen(true)}
            className="px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 border border-slate-700 text-slate-200 flex items-center gap-1.5"
          >
            <BookOpen className="w-3.5 h-3.5 text-cyan-400" /> 60s Rulebook
          </button>
        </div>
      </header>
      {showReplay && gameState && <Replay live={gameState} close={() => setShowReplay(false)} />}

      {/* Error / Event Toast */}
      {toast && (
        <div className="fixed bottom-5 right-5 z-50 px-4 py-2.5 rounded-xl bg-rose-950/90 border border-rose-500 text-rose-200 text-xs font-semibold shadow-xl">
          {toast}
        </div>
      )}

      {/* Main Content Area */}
      <main className="flex-1 p-4 max-w-[1600px] w-full mx-auto">
        {view === "ARENA" && gameState && (
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-4 h-full">
            {/* Left 60% (7 cols): Interactive SVG Hex Island */}
            <div className="lg:col-span-7 flex flex-col gap-3">
              <HexBoardSVG
                state={gameState}
                buildMode={buildMode}
                selectedTrace={selectedTrace}
                onClickVertex={(vid) => {
                  sendWSAction({
                    action: "BUILD_OUTPOST",
                    player_id: gameState.active_pid,
                    vertex_id: vid,
                  });
                  setBuildMode("NONE");
                }}
                onClickEdge={(eid) => {
                  sendWSAction({
                    action: buildMode === "TOLL" ? "PLACE_TOLL" : "BUILD_LINK",
                    player_id: gameState.active_pid,
                    edge_id: eid,
                  });
                  setBuildMode("NONE");
                }}
              />

              {/* Time-Machine Replay Scrubber */}
              {(gameState.history_count ?? 0) > 1 && (
                <div className="rounded-xl border border-slate-800 bg-slate-900/70 px-4 py-2 flex items-center gap-3 text-xs">
                  <History className="w-4 h-4 text-cyan-400 shrink-0" />
                  <span className="text-slate-400 whitespace-nowrap">Time-Machine Scrub:</span>
                  <input
                    type="range"
                    min={0}
                    max={(gameState.history_count ?? 1) - 1}
                    defaultValue={(gameState.history_count ?? 1) - 1}
                    onChange={(e) =>
                      sendWSAction({
                        action: "RESTORE_SNAPSHOT",
                        snapshot_index: parseInt(e.target.value, 10),
                      })
                    }
                    className="w-full accent-cyan-400"
                  />
                </div>
              )}
            </div>

            {/* Right 40% (5 cols): Player HUD + Algorithm Brain Inspector */}
            <div className="lg:col-span-5 flex flex-col gap-4">
              <PlayerHud
                state={gameState}
                buildMode={buildMode}
                setBuildMode={setBuildMode}
                onAction={sendWSAction}
                onAskOracle={handleAskOracle}
              />
              <BrainInspector
                traces={gameState.ai_traces}
                logs={gameState.logs}
                selectedTrace={selectedTrace}
                onSelectTrace={setSelectedTrace}
              />
            </div>
          </div>
        )}

        {view === "BENCHMARK" && <BenchmarkLab />}

                {view === "LOBBY" && (
          <div className="max-w-xl mx-auto rounded-2xl border border-slate-800 bg-slate-900/70 p-6 space-y-5">
            <h2 className="text-base font-bold text-cyan-300 flex items-center gap-2">
              <Zap className="w-4 h-4" /> LAN Multiplayer &amp; Deterministic Seed Explorer
            </h2>

            <div className="space-y-2">
              <label className="text-xs text-slate-400">
                Create Room with Optional 6-Character Backtracking Seed
              </label>
              <div className="flex gap-2">
                <input
                  type="text"
                  maxLength={6}
                  placeholder="e.g. ALGO26"
                  value={customSeed}
                  onChange={(e) => setCustomSeed(e.target.value.toUpperCase())}
                  className="flex-1 bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-sm font-mono uppercase"
                />
                <button
                  onClick={() => createNewRoom("STANDARD", customSeed)}
                  className="px-4 py-2 rounded-lg bg-cyan-500 hover:bg-cyan-400 text-slate-950 font-bold text-xs flex items-center gap-1.5"
                >
                  <PlusCircle className="w-4 h-4" /> Create Room
                </button>
              </div>
            </div>

            <div className="space-y-2 pt-3 border-t border-slate-800">
              <label className="text-xs text-slate-400">
                Join Existing LAN Room Code (Active Room:{" "}
                <strong className="text-amber-300">{gameState?.room_id}</strong>)
              </label>
              <div className="flex gap-2">
                <input
                  type="text"
                  maxLength={6}
                  placeholder="ROOM ID"
                  value={joinCode}
                  onChange={(e) => setJoinCode(e.target.value.toUpperCase())}
                  className="flex-1 bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-sm font-mono uppercase"
                />
                <button
                  onClick={() => {
                    if (joinCode.length === 6) {
                      connectRoomWebSocket(joinCode);
                      setView("ARENA");
                    }
                  }}
                  className="px-4 py-2 rounded-lg bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-bold text-xs"
                >
                  Join Room
                </button>
              </div>
            </div>
          </div>
        )}
      </main>

      {/* 60-Second Onboarding Rulebook Modal */}
      {rulebookOpen && (
        <div className="fixed inset-0 z-50 bg-black/75 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="max-w-xl w-full rounded-2xl border border-cyan-500/40 bg-slate-900 p-6 space-y-4">
            <div className="flex items-center justify-between border-b border-slate-800 pb-3">
              <h2 className="font-bold text-cyan-300">
                HexDominion Pro — 60-Second Rulebook
              </h2>
              <button
                onClick={() => setRulebookOpen(false)}
                className="text-xs px-2.5 py-1 rounded bg-slate-800 text-slate-300"
              >
                Got it
              </button>
            </div>
            <ul className="space-y-2.5 text-xs text-slate-300 leading-relaxed">
              <li>
                <strong className="text-cyan-300">1. Outpost Yield (Independent Set):</strong>{" "}
                No two Outposts can occupy adjacent vertices. Yields{" "}
                <code className="text-amber-300">floor(pips/3) + 1 VP</code>.
              </li>
              <li>
                <strong className="text-amber-300">2. Resource Diversity (Set Cover):</strong>{" "}
                Collect distinct terrains: 3 types = +2 VP, 4 types = +4 VP, all 5 = +7 VP.
              </li>
              <li>
                <strong className="text-emerald-300">3. Longest Supply Chain (DFS):</strong>{" "}
                Longest simple edge path (min length 4) earns +3 VP.
              </li>
              <li>
                <strong className="text-purple-300">4. Network Connectivity (BFS):</strong>{" "}
                +2 VP if all your Outposts (min 3) belong to a single connected component.
              </li>
            </ul>
          </div>
        </div>
      )}
    </div>
  );
}
