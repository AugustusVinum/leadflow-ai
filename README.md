<div align="center">
  <h1>⚡ LeadFlow AI</h1>
  <p><strong>AI-powered B2B lead qualification and personalized outreach automation</strong></p>
  <p>
    <img src="https://img.shields.io/badge/Python-3.12-blue?style=flat-square&logo=python" />
    <img src="https://img.shields.io/badge/FastAPI-0.110-green?style=flat-square&logo=fastapi" />
    <img src="https://img.shields.io/badge/SQLite-WAL_Mode-blue?style=flat-square&logo=sqlite" />
    <img src="https://img.shields.io/badge/OpenAI-Pluggable-gray?style=flat-square&logo=openai" />
    <img src="https://img.shields.io/badge/License-MIT-yellow?style=flat-square" />
  </p>
</div>

---

## What It Does

Sales teams waste 60–80% of their time manually qualifying leads that will never convert. **LeadFlow AI automates the entire top-of-funnel qualification pipeline:**

1. **Upload** a raw CSV of prospects
2. **Score** each lead automatically (0–100) based on decision-maker seniority and industry relevance
3. **Generate** a personalized cold outreach email for every lead
4. **Prioritize** by Hot / Warm / Cold category in a real-time dashboard

> Built to demonstrate a production-grade AI automation system. Runs fully locally — **no API key needed out of the box**.

---

## Live Demo

![LeadFlow AI Dashboard](https://placehold.co/900x450/11141c/4f8ef7?text=LeadFlow+AI+Dashboard)

> *To see a real demo: clone, install, and upload `data/sample_leads.csv`*

---

## Key Features

| Feature | Detail |
|---|---|
| 📥 **Smart CSV Ingestion** | Handles messy headers (`Job Title` → `role`), skips invalid rows, rejects duplicate emails gracefully |
| 🧠 **AI Lead Scoring** | 0–100 score from role seniority × industry relevance × email trust signals |
| ✉️ **Personalized Outreach** | Category-aware emails with dynamic tone (direct for Hot, soft for Cold) |
| 🔄 **Dual AI Architecture** | Local simulation (zero cost) or OpenAI GPT-4 (one env var to toggle) |
| 📊 **Live Dashboard** | Metric cards, sortable table, score bars, animated detail drawer |
| 🔁 **1-Click Retry** | Failed leads retried without re-uploading |
| 📤 **CSV Export** | Download scored results with generated messages |
| 🛡️ **Production Patterns** | `asyncio.Lock`, concurrency control, status lifecycle, structured logging |

---

## Architecture

```
┌────────────────────────────────────────────────┐
│                  Browser UI                    │
│         (Vanilla JS / Custom CSS)              │
└────────────────────┬───────────────────────────┘
                     │ HTTP
┌────────────────────▼───────────────────────────┐
│              FastAPI Backend                   │
│                                                │
│  POST /upload      →  CSV Parser + DB          │
│  POST /process     →  Async Pipeline           │
│  POST /retry-errors→  Error Recovery           │
│  GET  /metrics     →  Pipeline Stats           │
│  GET  /config      →  System Mode              │
│  GET  /export      →  CSV Download             │
└──────────┬──────────────────┬──────────────────┘
           │                  │
┌──────────▼──────┐  ┌────────▼─────────────────┐
│  SQLite (WAL)   │  │   AI Service Layer        │
│                 │  │                           │
│  leads          │  │  USE_REAL_AI=false:       │
│  results        │  │  Rule-based heuristics    │
│  (UNIQUE email) │  │                           │
└─────────────────┘  │  USE_REAL_AI=true:        │
                     │  OpenAI GPT-4o-mini       │
                     └───────────────────────────┘
```

### Dual AI Mode

This is the core architectural decision of this project. The AI layer is **fully abstracted** behind a service interface:

```python
# Zero cost, instant, great for demos
USE_REAL_AI=false  →  Rule-based scoring + template messaging

# Production-grade, client provides API key
USE_REAL_AI=true   →  OpenAI GPT-4o-mini scoring + dynamic emails
```

This means:
- You can run a flawless demo **without spending a dollar**
- A real client can plug their OpenAI key into `.env` and go live immediately
- Swapping the AI backend requires **zero code changes**

---

## How the Local AI Works

When `USE_REAL_AI=false`, the engine uses weighted heuristics to simulate intelligent scoring:

**Scoring Engine (`services/scoring.py`):**
- **Role Seniority:** CEO/CTO = +30pts, VP = +24pts, Manager = +14pts, Intern = +2pts
- **Industry Relevance:** SaaS/FinTech = +24pts, Healthcare = +20pts, Retail = +10pts
- **Email Domain:** Corporate domain = +3pts, Gmail/Yahoo = -4 to -8pts
- **Noise factor:** `±5` randomness so scores look dynamic, not robotic

**Messaging Engine (`services/messaging.py`):**
- Category-specific template banks (4 subjects × 2 bodies per category)
- All fields (`{name}`, `{role}`, `{company}`, `{industry}`) dynamically injected
- Tone calibrated: aggressive CTA for Hot, resource offer for Cold

---

## Tech Stack

| Layer | Technology | Why |
|---|---|---|
| **Backend** | Python · FastAPI · Pydantic | Async-native, type-safe, auto-docs |
| **Database** | SQLite (WAL mode) | Zero-config, concurrent reads, portable |
| **Frontend** | Vanilla JS · Custom CSS | Zero build step, instant load, no framework bloat |
| **AI (opt-in)** | OpenAI `gpt-4o-mini` | Cheapest capable model when real AI is needed |

---

## Quick Start

**Requirements:** Python 3.10+ (no Docker, no npm, no database server)

```bash
# 1. Clone
git clone https://github.com/YOUR_USERNAME/leadflow-ai.git
cd leadflow-ai

# 2. Create virtual environment
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate

# 3. Install dependencies
pip install -r backend/requirements.txt

# 4. Run (no .env needed for simulation mode)
uvicorn backend.main:app --reload --port 8000
```

Open **http://localhost:8000** → Upload `data/sample_leads.csv` → Click **⚡ Process All**

---

## Configuration

```bash
cp .env.example .env
```

| Variable | Default | Description |
|---|---|---|
| `USE_REAL_AI` | `false` | `true` = OpenAI, `false` = local simulation |
| `OPENAI_API_KEY` | — | Required only when `USE_REAL_AI=true` |
| `OPENAI_MODEL` | `gpt-4o-mini` | Any OpenAI chat model |
| `MAX_CONCURRENT` | `5` | Max parallel leads processed simultaneously |

---

## API Reference

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/upload` | Upload CSV file of leads |
| `POST` | `/process` | Score + generate messages for all pending leads |
| `POST` | `/retry-errors` | Re-process all failed leads |
| `GET` | `/leads` | All leads (`?category=hot\|warm\|cold`) |
| `GET` | `/leads/{id}` | Single lead with full details |
| `GET` | `/metrics` | Pipeline stats (total, hot, warm, cold, errors) |
| `GET` | `/config` | Current AI mode and settings |
| `GET` | `/export` | Download all results as CSV |
| `DELETE` | `/leads` | Clear all data |

**Interactive docs:** http://localhost:8000/docs

---

## Project Structure

```
leadflow-ai/
├── backend/
│   ├── main.py                 # FastAPI app, lifespan, CORS, static files
│   ├── config.py               # USE_REAL_AI toggle + env settings
│   ├── db/
│   │   └── database.py         # SQLite WAL, UNIQUE constraints, CHECK constraints
│   ├── models/
│   │   └── lead.py             # Pydantic models (Lead, ScoreResult, MessageResult)
│   ├── routes/
│   │   └── leads.py            # All HTTP endpoints + processing pipeline
│   └── services/
│       ├── scoring.py          # Lead scoring (local heuristics / OpenAI)
│       └── messaging.py        # Email generation (templates / OpenAI)
├── frontend/
│   └── index.html              # Single-file SaaS dashboard
├── data/
│   └── sample_leads.csv        # 10 diverse sample leads for testing
├── .env.example                # Environment variable template
├── .gitignore
├── requirements.txt
└── README.md
```

---

## Production Considerations

This is a portfolio/demo project. For a production deployment you would add:

- [ ] **Authentication** — JWT-based auth with FastAPI `Depends`
- [ ] **Database Migration** — PostgreSQL via SQLAlchemy + Alembic
- [ ] **Background Jobs** — Celery + Redis instead of inline `asyncio`
- [ ] **Rate Limiting** — Per-IP limits via `slowapi`
- [ ] **Containerization** — Docker + Docker Compose
- [ ] **Email Delivery** — SendGrid / Resend API integration
- [ ] **Data Enrichment** — Apollo / Clearbit API for auto-filling missing lead data

---

## License

MIT — free to use, fork, and modify.

---

<div align="center">
  <p>Built by <a href="https://github.com/YOUR_USERNAME">@YOUR_USERNAME</a></p>
  <p><em>Open to freelance projects and full-time opportunities — <a href="mailto:YOUR_EMAIL">reach out</a></em></p>
</div>
