<p align="center">
  <img src="https://img.shields.io/badge/status-active-success.svg" alt="Status" />
  <img src="https://img.shields.io/badge/license-MIT-blue.svg" alt="License" />
  <img src="https://img.shields.io/badge/Python-3.10+-green.svg" alt="Python" />
  <img src="https://img.shields.io/badge/Node.js-18+-brightgreen.svg" alt="Node.js" />
</p>

<h1 align="center">Lixivium</h1>

<p align="center">
  <strong>Visual Data Cleaning Tool — 可视化数据清洗工具</strong>
</p>

<p align="center">
  Drag, connect, configure → Auto-generate Pandas / SQL / PySpark code → Live preview
</p>

<p align="center">
  <a href="#-features">Features</a> •
  <a href="#-quick-start">Quick Start</a> •
  <a href="#-architecture">Architecture</a> •
  <a href="#-node-types">Node Types</a> •
  <a href="#-project-structure">Structure</a>
</p>

---

## ✨ Features

- **🎨 Visual Workflow Builder** — React Flow-based canvas with drag-and-drop nodes
- **🐼 Multi-Language Code Generation** — Outputs Pandas, SQL (CTE-based), and PySpark
- **📊 Real-Time Preview** — DuckDB-powered execution engine for instant data preview
- **📂 Drag-and-Drop CSV Import** — Drop `.csv` files directly onto the canvas, auto-parse columns
- **🪟 Glassmorphism UI** — Frosted glass panels with smooth animations
- **↩️ Undo/Redo** — 50-step history stack
- **💾 Script Export** — Download generated code as `.py` or `.sql` files
- **⚡ Monaco Editor** — VS Code-quality code editing with syntax highlighting

## 🚀 Quick Start

### Prerequisites

- **Python 3.10+**  
- **Node.js 18+**

### Install

```bash
# Clone the repo
git clone https://github.com/your-username/lixivium.git
cd lixivium

# Backend dependencies
cd backend
pip install -r requirements.txt

# Frontend dependencies
cd ../frontend
npm install
```

### Run

```bash
# From project root — single command
python start.py
```

Or manually in two terminals:

```bash
# Terminal 1 — Backend
cd backend
uvicorn main:app --host 0.0.0.0 --port 8000

# Terminal 2 — Frontend
cd frontend
npm run dev
```

Then open **http://localhost:3000**

### Quick Demo

1. Drag **CSV Input** from the sidebar to the canvas (or drop a `.csv` file directly)
2. Drag a **Filter** node and connect it to the CSV node
3. Click the Filter node to configure it (e.g. `age > 30`)
4. Drag a **Data Preview** node and connect it to the Filter
5. Click **Run Preview** — see the filtered data in the table
6. Switch between **Pandas / SQL / PySpark** tabs to view generated code

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────┐
│                    Frontend (React)                  │
│  ┌─────────┐  ┌──────────┐  ┌──────┐  ┌──────────┐ │
│  │ Sidebar │  │  Canvas  │  │ Code │  │  Data    │ │
│  │ (nodes) │  │(React    │  │Editor│  │  Table   │ │
│  │         │  │  Flow)   │  │Monaco│  │ AG Grid  │ │
│  └─────────┘  └──────────┘  └──────┘  └──────────┘ │
│                      ↕ API                          │
├─────────────────────────────────────────────────────┤
│                   Backend (FastAPI)                  │
│  ┌──────────────┐  ┌──────────────┐  ┌───────────┐ │
│  │  IR Layer    │  │  Codegen     │  │ Executor  │ │
│  │  (graph.py)  │→ │ pandas_gen   │→ │ DuckDB    │ │
│  │              │  │ sql_gen      │  │           │ │
│  │              │  │ pyspark_gen  │  │           │ │
│  └──────────────┘  └──────────────┘  └───────────┘ │
└─────────────────────────────────────────────────────┘
```

### Core Flow

```
User drags "Drop NA" node
        ↓
IR Layer → DropNaNode(config: {how: "any"})
        ↓
Pandas Generator → df.dropna(how="any")
SQL Generator   → WHERE col IS NOT NULL
PySpark Generator → df.dropna(how="any")
        ↓
Frontend Monaco Editor displays code
DuckDB executes SQL for live preview
```

## 🧩 Node Types

| Category | Node | Pandas | SQL |
|----------|------|--------|-----|
| 📥 Source | **CSV Input** | `pd.read_csv()` | `read_csv_auto()` |
| | **Database Input** | `pd.read_sql()` | raw query |
| 🔄 Transform | **Filter** | `df[df.col > 0]` | `WHERE col > 0` |
| | **Drop NA** | `df.dropna()` | `WHERE col IS NOT NULL` |
| | **Fill NA** | `df.fillna()` | `COALESCE(col, val)` |
| | **Drop Duplicates** | `df.drop_duplicates()` | `SELECT DISTINCT` |
| | **Rename Column** | `df.rename()` | `SELECT old AS new` |
| | **Select Columns** | `df[["a","b"]]` | `SELECT a, b` |
| | **Type Convert** | `df.astype()` | `CAST(col AS type)` |
| | **Sort** | `df.sort_values()` | `ORDER BY` |
| | **Group Agg** | `df.groupby().agg()` | `GROUP BY` |
| | **Join** | `df.merge()` | `JOIN` |
| | **Derive Column** | `df["new"] = expr` | `SELECT *, expr AS new` |
| 📤 Output | **CSV Output** | `df.to_csv()` | `COPY ... TO` |
| | **Database Output** | `df.to_sql()` | `CREATE TABLE AS` |
| | **Data Preview** | `df.head(100)` | `LIMIT 100` |

## 🛠️ Tech Stack

| Layer | Technology | Purpose |
|-------|-----------|---------|
| **Canvas** | React Flow | Node drag-and-drop, edges, minimap |
| **Code Editor** | Monaco Editor | VS Code kernel, syntax highlighting |
| **State** | Zustand | Lightweight store with undo/redo |
| **UI** | Ant Design 5 | Drawers, forms, uploads, popovers |
| **Data Grid** | AG Grid | Million-row smooth scrolling |
| **Backend** | FastAPI | Async REST + WebSocket |
| **Execution** | DuckDB | In-memory analytical SQL engine |
| **Codegen** | Template Method | Per-language code generators |
| **Styling** | CSS Glassmorphism | Frosted glass panels, animations |

## 📁 Project Structure

```
lixivium/
├── start.py                    # One-click launcher
├── LICENSE
├── README.md
│
├── shared/                     # Shared TypeScript types
│   └── types/
│       ├── nodes.ts            # 16 node type definitions
│       └── workflow.ts         # Workflow & codegen types
│
├── backend/                    # FastAPI backend
│   ├── main.py                 # Entry point (CORS + routes)
│   ├── requirements.txt
│   └── engine/
│       ├── ir/
│       │   └── graph.py        # IR graph (topological sort, validation)
│       ├── codegen/
│       │   ├── pandas_gen.py   # IR → Pandas
│       │   ├── sql_gen.py      # IR → SQL (CTE)
│       │   └── pyspark_gen.py  # IR → PySpark
│       └── executor/
│           └── duckdb_executor.py  # Live preview engine
│
├── frontend/                   # React frontend
│   ├── vite.config.ts
│   └── src/
│       ├── App.tsx             # Main layout (glass 3-column)
│       ├── index.css           # Glassmorphism theme + animations
│       ├── stores/             # Zustand stores
│       └── components/
│           ├── Sidebar/        # Node palette
│           ├── Canvas/         # React Flow canvas + custom nodes
│           ├── CodeEditor/     # Monaco editor
│           ├── DataTable/      # AG Grid preview
│           └── History/        # Undo/redo panel
│
├── uploads/                    # Uploaded CSV files
└── tests/
```

## 📄 License

MIT © 2024
