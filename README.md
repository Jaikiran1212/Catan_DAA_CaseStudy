# HexDominion Pro — Catan DAA Case Study

A full-stack strategy board game simulation inspired by **Settlers of Catan**, built as a Design and Analysis of Algorithms (DAA) case study. It features real-time multiplayer/AI gameplay over WebSockets, interactive SVG hex board rendering, an AI decision inspector, and an algorithm benchmarking lab.

## Features

* **Graph-Based Hex Board (`graph_board.py`)**: Models tiles, vertices, and edges as a graph structure to validate settlements, cities, roads, and longest-path calculations.
* **Rules Engine (`rules_engine.py`)**: Enforces resource distribution, building costs, turn phases, and victory point conditions.
* **AI Agents (`ai_agents.py`)**: Evaluates board states and selects optimal moves using heuristic and algorithmic strategies.
* **Brain Inspector (`BrainInspector.tsx`)**: Visualizes AI decision-making weights and candidate move evaluations in real time.
* **Benchmark Lab (`BenchmarkLab.tsx` & `benchmark_runner.py`)**: Compares algorithm execution time, move quality, and win rates across simulated matches.
* **Real-Time WebSocket Server (`run_server.py`)**: Handles live game rooms, state synchronization, and REST API endpoints.

## Tech Stack

* **Backend**: Python, WebSockets, SQLite (`hexdominion_pro.db`)
* **Frontend**: React, TypeScript, Vite, Tailwind CSS

## Project Structure

```text
Catan_DAA_CaseStudy/
├── backend/
│   ├── api/            # REST routes and request/response schemas
│   ├── core/           # Graph board, rules engine, AI agents, constants
│   ├── services/       # Game room manager and benchmark runner
│   └── tests/          # Core DAA unit tests
├── frontend/
│   └── src/
│       ├── components/ # HexBoardSVG, PlayerHud, BrainInspector, BenchmarkLab
│       └── types/      # TypeScript game state interfaces
├── requirements.txt    # Python dependencies
└── run_server.py       # Backend server entry point
```

## Getting Started

### Prerequisites
* **Python 3.9+**
* **Node.js 18+** and **npm**

### 1. Start the Backend Server
```bash
# Create and activate a virtual environment
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install Python dependencies
pip install -r requirements.txt

# Run the backend server (starts on http://localhost:8000)
python run_server.py
```

### 2. Start the Frontend Client
Open a second terminal window:
```bash
cd frontend

# Install Node dependencies
npm install

# Start the Vite dev server (starts on http://localhost:5173)
npm run dev
```

Open **`http://localhost:5173`** in your browser to create a room, play against AI agents, or run algorithm benchmarks.

## Running Tests
```bash
pytest backend/tests/
```
