# Call Center Analytics — End-to-End Application

An end-to-end Databricks solution for automated call center quality scoring. This project walks through synthetic data generation, AI-powered transcript scoring, infrastructure provisioning (Lakebase, service principals, Databricks Apps), agent deployment, and a production-ready FastAPI web application — all on Databricks.

## Architecture Overview

```
┌──────────────────────────────────────────────────────────────────────┐
│  01 - Data Setup (Databricks Notebooks)                              │
│  Generate synthetic call records → AI-generate transcripts →         │
│  AI-score transcripts → Gold Delta table (call_center_scores)        │
└────────────────────────────┬─────────────────────────────────────────┘
                             │ Change Data Feed
┌────────────────────────────▼─────────────────────────────────────────┐
│  02 - Infrastructure Setup (Databricks Notebook)                     │
│  Service Principal · Security Group · Lakebase Instance ·            │
│  Databricks App · Reverse Sync (Delta → Lakebase PostgreSQL)         │
└────────────────────────────┬─────────────────────────────────────────┘
                             │
┌────────────────────────────▼─────────────────────────────────────────┐
│  03 - Agent Setup (Databricks Notebook + MLflow)                     │
│  Unity Catalog functions · LangGraph ResponsesAgent ·                │
│  Model Serving endpoint                                              │
└────────────────────────────┬─────────────────────────────────────────┘
                             │
┌────────────────────────────▼─────────────────────────────────────────┐
│  04 - Call Center App (FastAPI + Vanilla HTML/CSS)                    │
│  All Calls view · CCR Performance view · Human Evaluation overrides · │
│  AI Agent sidebar · Side-by-side comparison                          │
└──────────────────────────────────────────────────────────────────────┘
```

## Prerequisites

- A Databricks workspace with Unity Catalog enabled
- Serverless compute access
- Access to Foundation Model APIs (e.g. `databricks-gpt-5-2`, `databricks-claude-opus-4-6`)
- Python 3.10+

---

## Step 1 — Data Setup (`01_call_center_data_setup/`)

These Databricks notebooks generate synthetic demo data and must be run on serverless compute.

### 1a. Configure Environment

Edit `env.py` at the repo root to set your catalog and schema:

```python
CATALOG = "your_catalog"
SCHEMA = "your_schema"
```

### 1b. Generate Call Records (`01_call_center_records_setup.py`)

Creates two Delta tables:

| Table | Description | Approx. Rows |
|-------|-------------|-------------|
| `identified_member_data` | Synthetic member demographics & enrollment | 10,000 |
| `historical_telephonic_outreach` | 18 months of call history | ~50,000 |

### 1c. Generate Transcripts & Score Calls (`02_transcriptions.py`)

1. Samples 30 members and filters to connected / voicemail calls.
2. Maps healthcare call purposes to telco-themed equivalents and assigns named reps.
3. Uses `ai_query()` to generate realistic call transcripts.
4. Scores each transcript with a structured AI prompt producing a JSON scorecard (0–48 scale across 6 criteria).
5. Summarizes each transcript with `ai_summarize()`.
6. Saves the final Gold table `call_center_scores` with Change Data Feed enabled.

---

## Step 2 — Infrastructure Setup (`02_app_infra_setup/`)

Run **`Updated Infra Builder (RUN ALL).py`** on serverless compute. It orchestrates the helper modules (`apps.py`, `groups.py`, `lakebase.py`, `service_principals.py`) to provision everything in one pass.

### What it creates

| Resource | Purpose |
|----------|---------|
| **Databricks App** | Hosting target for the FastAPI application |
| **Service Principal** | Identity for local development (OAuth client credentials) |
| **Security Group** | Single group to manage Lakebase access for both the local SP and the App SP |
| **Lakebase Instance** | Autoscaling PostgreSQL serving layer |
| **Lakebase Database** | `public` database within the instance |
| **Reverse Sync** | Continuous sync of `call_center_scores` → `call_center_scores_sync` in Lakebase |
| **Human Evaluations Table** | `human_evaluations` table created directly in Lakebase for the app to write to |

### Manual steps after running

1. The notebook prints your credentials — **copy them into a `.env` file** in `04_call_center_app/` (see `example.env` for the template).
2. The notebook outputs a link to your workspace's group settings — **add both the local service principal and the App's service principal to the security group**.
3. In the Lakebase console, grant the security group the **superuser** role on the instance.

---

## Step 3 — Agent Setup (`03_agent_setup/`)

These notebooks create and deploy a LangGraph-based AI agent that can answer questions about individual call center rep performance.

### 3a. Create Unity Catalog Functions (`create_functions.py`)

Registers two UC functions:

| Function | Description |
|----------|-------------|
| `get_call_center_scores_by_rep(rep_id)` | Returns scorecard data for a given rep |
| `get_rep_id_by_name(rep_name)` | Looks up a rep's ID by their name |

Also creates a `call_center_rep_lookup` table from distinct reps in the scored data.

### 3b. Author & Deploy the Agent (`responses-agent-langgraph.py`)

1. Defines a LangGraph tool-calling agent (`agent.py`) backed by a Databricks-hosted LLM.
2. Wraps the agent with MLflow's `ResponsesAgent` interface for Mosaic AI compatibility.
3. Evaluates the agent with Mosaic AI Agent Evaluation.
4. Logs the model, registers it in Unity Catalog, and deploys it to a Model Serving endpoint.

The deployed endpoint is what the web app calls via `DATABRICKS_AGENT_ENDPOINT`.

---

## Step 4 — Call Center App (`04_call_center_app/`)

A production-ready FastAPI web application for viewing and analyzing call center transcripts with automated quality scorecards.

### Technologies

| Technology | Why |
|------------|-----|
| **FastAPI** | Modern, fast, type-safe Python web framework |
| **Uvicorn** | High-performance ASGI server |
| **Databricks SDK** | OAuth authentication & Lakebase token generation |
| **Lakebase (PostgreSQL)** | Autoscaling serving layer bridging Lakehouse and operational apps |
| **psycopg2** | PostgreSQL driver for Lakebase connectivity |
| **HTML5 / CSS3** | Responsive single-page frontend |

### Features

- **All Calls View** — Browse and filter call transcripts by member ID, date range, minimum score, and rep
- **CCR Performance View** — Aggregate stats (total calls, avg/min/max scores) per call center rep
- **Human Evaluation & Override** — Override AI scores with human expert review; track reviewer and timestamp
- **AI Agent Sidebar** — Floating chat interface backed by the deployed LangGraph agent
- **Side-by-Side Comparison** — Compare up to 4 calls to spot trends
- **Quality Scorecards** — Color-coded (green/yellow/red) drill-down into 6 scoring criteria
- **Full Transcripts & Summaries** — AI-generated summaries and complete call transcripts

### Getting Started

1. **Install dependencies:**

   ```bash
   cd 04_call_center_app
   pip install -r requirements.txt
   ```

2. **Set up environment variables:**

   Copy `example.env` to `.env` and fill in the values printed by Step 2:

   ```
   DATABRICKS_HOST=https://your-workspace.cloud.databricks.com
   DATABRICKS_CLIENT_ID=<from Step 2>
   DATABRICKS_CLIENT_SECRET=<from Step 2>
   LAKEBASE_INSTANCE_NAME=telco-call-center
   LAKEBASE_DB_NAME=public
   DATABRICKS_AGENT_ENDPOINT=<from Step 3 deployment>
   ```

3. **Run the application:**

   ```bash
   python app.py
   ```

4. **Open** `http://localhost:8000`

### API Endpoints

#### Call Analytics
- `GET /api/calls` — List all calls (optional filters: `member_id`, `min_score`, `start_date`, `end_date`, `call_center_rep_id`)
- `GET /api/calls/{call_id}` — Full details for a specific call (transcript + scorecard)

#### Call Center Representatives
- `GET /api/ccrs` — List all rep IDs
- `GET /api/ccrs/{ccr_id}/stats` — Aggregate performance stats for a rep

#### Human Evaluations
- `POST /api/evaluations/init-table` — Initialize human evaluations table (first-time setup)
- `GET /api/evaluations/{call_id}` — Get human evaluation for a call
- `POST /api/evaluations/{call_id}` — Save/update human evaluation
- `DELETE /api/evaluations/{call_id}` — Delete human evaluation (revert to AI scores)
- `GET /api/evaluations/` — List all call IDs with human evaluations

#### AI Agent
- `POST /api/agent/chat` — Send messages to the AI assistant

#### System
- `GET /health` — Health check

### Database Schema

**`call_center_scores_sync`** (reverse-synced from Delta Lake — read-only):

| Column | Type |
|--------|------|
| `call_id` | TEXT PRIMARY KEY |
| `member_id` | TEXT |
| `rep_id` / `rep_name` | TEXT |
| `call_date` / `call_time` | TEXT |
| `call_outcome` / `call_purpose` | TEXT |
| `call_duration_seconds` | INTEGER |
| `transcript` | TEXT |
| `scorecard_json` | JSONB |
| `total_score` | INTEGER |
| `transcript_summary` | TEXT |

**`human_evaluations`** (app-managed):

| Column | Type |
|--------|------|
| `evaluation_id` | SERIAL PRIMARY KEY |
| `call_id` | TEXT NOT NULL UNIQUE |
| `evaluator_name` | TEXT |
| `evaluation_date` | TIMESTAMP |
| `scorecard_overrides` | JSONB |
| `total_score_override` | INTEGER |
| `feedback_text` | TEXT |

AI scores remain the source of truth in the synced table; human overrides are stored separately and merged at query time, with the UI clearly indicating human-reviewed calls.

### Deployment

The app is designed to be deployed as a **Databricks App**. See `app.yaml` for the deployment configuration. The Databricks App's service principal must be a member of the security group created in Step 2 to access Lakebase.

---

## Repository Structure

```
├── env.py                          # Catalog & schema config (shared by notebooks)
├── 01_call_center_data_setup/
│   ├── 01_call_center_records_setup.py   # Generate synthetic member & call data
│   └── 02_transcriptions.py              # AI transcripts, scoring, summaries
├── 02_app_infra_setup/
│   ├── 00-readme.md                      # Quick-start for this step
│   ├── Updated Infra Builder (RUN ALL).py # Main orchestrator notebook
│   ├── apps.py                           # Databricks App helper
│   ├── groups.py                         # Security group helper
│   ├── lakebase.py                       # Lakebase instance & connection helper
│   └── service_principals.py             # Service principal helper
├── 03_agent_setup/
│   ├── create_functions.py               # UC functions for agent tools
│   ├── agent.py                          # LangGraph agent definition
│   └── responses-agent-langgraph.py      # Author, evaluate, & deploy the agent
└── 04_call_center_app/
    ├── app.py                            # FastAPI entry point
    ├── app.yaml                          # Databricks App deployment config
    ├── example.env                       # Environment variable template
    ├── requirements.txt                  # Python dependencies
    ├── frontend/
    │   └── index.html                    # Single-page frontend
    ├── routers/                          # FastAPI route modules
    ├── services/                         # Singleton services (Lakebase, etc.)
    └── instructions/                     # Step-by-step build instructions
```
