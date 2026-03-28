
<div align="center">
  <h1>⚡ LeadFlow AI</h1>
  <p><strong>Automate lead qualification and personalized outreach in seconds</strong></p>
  <p>Upload raw leads → instantly score, prioritize, and generate ready-to-send emails</p>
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

Manually qualifying and responding to leads is repetitive and time-consuming.

**LeadFlow AI automates the top-of-funnel workflow:**

1. Upload a CSV of prospects
2. Automatically score each lead (0–100)
3. Categorize into **Hot / Warm / Cold**
4. Generate personalized outreach emails
5. View everything in a clean dashboard

Built as a **production-style AI automation system** with real-world use cases.

---

## Business Value

* ⏱️ Reduces manual lead qualification work
* 🎯 Helps prioritize high-value prospects
* ✉️ Generates outreach messages instantly
* 📈 Allows teams to focus on closing instead of filtering

This reflects the type of automation systems I build for businesses.

---

## Use Cases

* Sales teams processing lead lists
* Agencies running outbound campaigns
* Founders validating prospects
* Recruiters prioritizing candidates

---

## Demo

![LeadFlow AI Dashboard](https://placehold.co/900x450/11141c/4f8ef7?text=LeadFlow+AI+Dashboard)

> Clone the repo, run locally, and upload `data/sample_leads.csv`

---

## Demo Flow

1. Upload CSV
2. Click “Process”
3. Instantly see:

   * Lead scores (Hot / Warm / Cold)
   * Generated outreach messages
   * Real-time metrics

⏱️ ~5–10 seconds for small datasets

---

## Key Features

| Feature               | Detail                                                         |
| --------------------- | -------------------------------------------------------------- |
| 📥 CSV Ingestion      | Handles messy headers, skips invalid rows, prevents duplicates |
| 🧠 Lead Scoring       | Based on role, industry, and data quality                      |
| ✉️ Message Generation | Context-aware outreach emails                                  |
| 🔄 Dual AI Mode       | Local simulation (free) or OpenAI (optional)                   |
| 📊 Dashboard          | Metrics, filtering, detailed lead view                         |
| 🔁 Retry System       | Reprocess failed leads                                         |
| 📤 Export             | Download results as CSV                                        |
| 🛡️ Backend Design    | Async processing, concurrency control, error handling          |

---

## Architecture

```
Browser UI (Vanilla JS)
        ↓
FastAPI Backend (Async)
        ↓
Processing Pipeline
        ↓
SQLite + AI Service Layer
```

---

## Dual AI Mode

```python
USE_REAL_AI=false  →  Local simulation (fast, free)
USE_REAL_AI=true   →  OpenAI (production use)
```

* No API key required for demo
* Easy to switch to real AI
* No code changes needed

---

## How the Local Mode Works

The system simulates AI behavior using heuristics:

* Role seniority (e.g., CEO > Manager)
* Industry relevance
* Email domain signals
* Small randomness for variation

This allows fast, cost-free demos while maintaining realistic output.

---

## Tech Stack

| Layer         | Technology                  |
| ------------- | --------------------------- |
| Backend       | Python · FastAPI · Pydantic |
| Database      | SQLite (WAL mode)           |
| Frontend      | Vanilla JS                  |
| AI (optional) | OpenAI (`gpt-4o-mini`)      |

---

## Quick Start

```bash
git clone https://github.com/AugustusVinum/leadflow-ai.git

cd leadflow-ai

python3 -m venv .venv
source .venv/bin/activate

pip install -r requirements.txt

uvicorn backend.main:app --reload --port 8000
```

Open: http://localhost:8000

---

## Configuration

```bash
cp .env.example .env
```

| Variable       | Description                  |
| -------------- | ---------------------------- |
| USE_REAL_AI    | Toggle simulation vs real AI |
| OPENAI_API_KEY | Required only if enabled     |
| OPENAI_MODEL   | Model to use                 |
| MAX_CONCURRENT | Parallel processing limit    |

---

## API Endpoints

| Method | Endpoint      | Description   |
| ------ | ------------- | ------------- |
| POST   | /upload       | Upload CSV    |
| POST   | /process      | Process leads |
| POST   | /retry-errors | Retry failed  |
| GET    | /leads        | List leads    |
| GET    | /metrics      | Stats         |
| GET    | /config       | Mode info     |
| GET    | /export       | Export CSV    |

Docs: http://localhost:8000/docs

---

## Project Structure

```
backend/
frontend/
data/
.env.example
README.md
requirements.txt
```

---

## Production Considerations

For real-world deployment:

* Authentication (JWT)
* PostgreSQL instead of SQLite
* Background jobs (Celery / Redis)
* Email sending integration
* External data enrichment APIs

---

## Availability

**Available for freelance and full-time opportunities**

I build:

* AI automation systems
* API integrations
* internal tools for businesses

Contact: augustusvinum381@gmail.com
GitHub: https://github.com/AugustusVinum

---