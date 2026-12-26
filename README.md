# Bashmaqawal Desktop (بشمقاول — نسخة سطح المكتب)

An AI-assisted construction ERP desktop application built with Python and **PySide6**, designed to manage projects, workforce, attendance, contracts, invoices, inventory, and financial operations with bilingual Arabic/English support.

> **نظرة عامة بالعربية:** نظام **بشمقاول (Bashmaqawal)** هو تطبيق سطح مكتب لإدارة شركات المقاولات والمشاريع الميدانية مبني باستخدام **PySide6** وقاعدة بيانات **SQLite / SQLAlchemy**، مع دعم كامل للغة العربية (RTL) والإنجليزية، وتكامل مع تقنيات الذكاء الاصطناعي المحلية والسحابية (Ollama / Qwen / RAG / Text-to-SQL)، وتصدير تقارير PDF وExcel.

---

## Key Features

- **Project & Contract Management** — Track active projects, contracts, schedules, and milestones (`ui/views/projects.py`, `ui/views/contracts.py`, `ui/views/calendar_view.py`).
- **Workforce & Attendance** — Manage workers, daily rates, attendance records, and editing workflows (`ui/views/workforce.py`).
- **Financials, Invoices & Inventory** — Track expenses, accounts, transactions, invoices, and site materials (`ui/views/financial.py`, `ui/views/invoices.py`, `ui/views/inventory.py`).
- **Analytics & Reporting** — Interactive charts, PDF reports (with Arabic reshaping & BiDi), Excel exports, and notifications (`utils/charts.py`, `utils/pdf_generator.py`, `utils/excel_export.py`, `utils/whatsapp_integration.py`).
- **Smart AI Capabilities** —
  - Local LLM integration via **Ollama** (`ai/ollama/`).
  - **Qwen** agent router & **Text-to-SQL** engine (`ai/qwen_engine/`).
  - **RAG** document assistant over the local construction knowledge base (`ai/rag/`, `knowledge_base/`).
  - Optional **Resource Optimizer** (`ai/optimizer/`), **PPE Safety Vision** (`ai/vision/`), and **BIM 3D Viewer** (`ui/widgets/bim_viewer.py`).
- **REST API Layer** — Companion API module (`api/rest_api.py`).
- **Bilingual UI & Theming** — Arabic (RTL) and English (LTR) with light/dark themes.

---

## Architecture & Directory Layout

The repository contains both the primary application (`main.py`, `ui/`, `database/`) and a refactored layered architecture (`main_new.py`, `src/`):

```text
Bashmaqawa_desktop/
├── main.py                  # Primary PySide6 entry point (login + MainWindow)
├── main_new.py              # Refactored entry point (ModernMainWindow, RTL)
├── auth.py                  # Authentication helpers
├── config.py                # Configuration loader (reads/writes config.json)
├── config.example.json      # Sanitized configuration template (copy to config.json)
├── build_exe.py             # Packaging / executable build script
├── requirements.txt         # Core and optional next-gen dependencies
├── QUICK_START.md           # Quick start guide for Qwen AI assistant
├── QWEN_SETUP.md            # Detailed Qwen setup documentation
├── ai/
│   ├── ollama/              # Local Ollama LLM service, prompts, queue, worker
│   ├── qwen_engine/         # Agent router, Text-to-SQL, DB schema, tools
│   ├── rag/                 # Document loader, vector store, RAG assistants
│   ├── optimizer/           # Resource scheduling & constraints
│   ├── vision/              # PPE safety detection worker
│   ├── legacy/ollama/       # Deprecated legacy Ollama implementation
│   ├── predictor.py         # Predictive analytics module
│   └── smart_ai_engine.py   # Unified smart AI engine
├── api/
│   └── rest_api.py          # REST API endpoints
├── database/
│   ├── models.py            # Database models
│   ├── manager.py           # Sync DB manager
│   ├── async_manager.py     # Async DB manager
│   ├── schema.py            # Schema initialization
│   └── schemas.py           # Pydantic schemas
├── knowledge_base/          # Arabic/English construction domain documents for RAG
├── scripts/
│   └── index_knowledge_base.py
├── src/                     # Layered refactored architecture
│   ├── app/container.py     # Dependency container
│   ├── data/                # db_context & repositories
│   ├── domain/services/     # Financial domain logic
│   ├── infrastructure/ai/   # RAG & vision service adapters
│   └── presentation/        # Modern QSS theme, ViewModels, and Views
├── ui/                      # Primary UI views, dialogs, widgets, and theme
├── utils/                   # Charts, PDF/Excel export, translation, notifications
└── assets/                  # Application icons
```

---

## Setup & Installation

### Prerequisites
- Python **3.10+** (tested with 3.11+)
- Optional: [Ollama](https://ollama.com/) for local LLM features
- Optional: Qwen / OpenAI-compatible API key (e.g., via Together AI)

### 1. Clone & Create Virtual Environment

```bash
git clone https://github.com/azmyayman-maker/Bashmaqawa_desktop.git
cd Bashmaqawa_desktop
python -m venv .venv
```

Activate the environment:
- **Windows (PowerShell):** `.venv\Scripts\Activate.ps1`
- **Linux / macOS:** `source .venv/bin/activate`

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

> **Note:** Heavy optional features (RAG, PPE Vision, OR-Tools Scheduler, BIM Viewer) are commented out inside `requirements.txt` — uncomment or install only the modules you need.

### 3. Configure the Application

Copy `config.example.json` to `config.json` and update the values locally:

```bash
cp config.example.json config.json
```

Alternatively, pass your Qwen API key via environment variable:

```powershell
$env:QWEN_API_KEY = "YOUR_API_KEY"
```

### 4. Run the Application

Primary UI (with login flow and SQLite initialization):
```bash
python main.py
```

Refactored modern UI:
```bash
python main_new.py
```

---

## Security Notice

- **Never commit `config.json`, `.env`, API keys, password hashes, or local SQLite databases (`*.db`, `*.sqlite*`).**
- `config.json` and `bashmaqawal.db` have been removed from version control and added to `.gitignore`.
- Always use `config.example.json` as a clean template for local configuration.
- If this repository was previously cloned or forked with credentials in earlier commits, rotate all passwords and API keys immediately.
