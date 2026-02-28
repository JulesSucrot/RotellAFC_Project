# RotellAFC — Data Pipeline & Dashboard

Centralized data platform for Armoric Fried Chicken :
- Sales ingestion from CSV
- KYC campaign feedback collection & NLP sentiment analysis (DistilBERT)
- Interactive Streamlit dashboard
- FastAPI streaming endpoint (Server-Sent Events)

---

## Project Structure

```
RotellAFC/
├── sales_data.csv          # Worldwide sales data
├── feedback_data.json      # KYC campaign feedback
├── main.py                 # Pipeline orchestrator
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
├── db/
│   ├── database.py         # SQLAlchemy engine (SQLite)
│   └── models.py           # ORM models
├── pipeline/
│   ├── ingest_sales.py     # CSV → sales table
│   ├── ingest_feedback.py  # JSON → feedback_raw table
│   └── nlp_analysis.py     # DistilBERT → feedback_processed table
├── api/
│   └── main.py             # FastAPI streaming sentiment API
└── dashboard/
    └── app.py              # Streamlit dashboard
```

---

## Option 1 — Run with Docker (recommended)

### Prerequisites
- [Docker Desktop](https://www.docker.com/products/docker-desktop/) installed and running

### Start all services

```bash
docker compose up --build
```

This will automatically :
1. Run the pipeline (CSV + JSON ingestion, NLP analysis)
2. Start the API once the pipeline is done
3. Start the dashboard once the pipeline is done

### Access

| Service | URL |
|---|---|
| Dashboard | http://localhost:8501 |
| API | http://localhost:8000 |
| Swagger (interactive docs) | http://localhost:8000/docs |

### Stop

```bash
docker compose down
```

---

## Option 2 — Run locally

### Prerequisites
- Python 3.13
- [Microsoft Visual C++ Redistributable](https://aka.ms/vs/17/release/vc_redist.x64.exe) (required by PyTorch on Windows)

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Run the pipeline

Ingests sales & feedback data, runs NLP sentiment analysis, creates `rotell_afc.db` :

```bash
py main.py
```

> First run downloads the DistilBERT model (~250 MB). Subsequent runs are instant.

### 3. Start the dashboard

```bash
py -m streamlit run dashboard/app.py
```

Open http://localhost:8501

### 4. Start the API

```bash
py -m uvicorn api.main:app --reload
```

Open http://localhost:8000/docs

---

## API Endpoints

### `POST /analyze` — Single comment
Analyzes one comment and saves the result to the database.

```bash
curl -X POST http://localhost:8000/analyze \
  -H "Content-Type: application/json" \
  -d '{"comment": "Great campaign!", "username": "user1", "campaign_id": "CAMP001"}'
```

Response :
```json
{
  "comment": "Great campaign!",
  "username": "user1",
  "campaign_id": "CAMP001",
  "sentiment": "POSITIVE",
  "score": 0.9998,
  "topic": "campaign"
}
```

### `POST /analyze/stream` — Batch streaming (SSE)
Analyzes multiple comments and streams results one by one as they are processed.

```bash
curl -X POST http://localhost:8000/analyze/stream \
  -H "Content-Type: application/json" \
  -d '{
    "comments": [
      {"comment": "Great campaign!", "username": "user1", "campaign_id": "CAMP001"},
      {"comment": "Too complicated.", "username": "user2", "campaign_id": "CAMP002"}
    ]
  }'
```

Response (streamed) :
```
data: {"comment": "Great campaign!", "sentiment": "POSITIVE", "score": 0.9998, ...}
data: {"comment": "Too complicated.", "sentiment": "NEGATIVE", "score": 0.9971, ...}
data: [DONE]
```

### `GET /feedbacks?limit=50`
Returns the latest processed feedbacks from the database.

---

## Data Model

| Table | Columns | Description |
|---|---|---|
| `sales` | id, username, sale_date, country, product, quantity, unit_price, total_amount | Global sales fact table |
| `feedback_raw` | id, username, feedback_date, campaign_id, comment | Raw KYC feedback |
| `feedback_processed` | id, sentiment, score, topic | NLP results |
| `countries` | id, name | Reference table |
| `products` | id, name | Reference table |

---

## Tech Stack

| Layer | Technology |
|---|---|
| Data processing | Python, Pandas |
| Database | SQLite, SQLAlchemy |
| NLP | HuggingFace Transformers, DistilBERT |
| API | FastAPI, Uvicorn |
| Dashboard | Streamlit, Plotly |
| Containerization | Docker, Docker Compose |
