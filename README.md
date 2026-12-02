# WealthFlow AI

> **Paper Trading — Virtual Funds Only.** WealthFlow AI runs **100% locally** on your computer using Docker Compose (PostgreSQL 16 with `pgvector` + Redis 7). It never deploys cloud services or executes real financial orders with actual brokerages.
>
> **Disclaimer:** *This is educational information, not investment advice.*

---

## System Architecture

WealthFlow AI is structured as a modular monolith around five core engines and shared infrastructure:

```mermaid
flowchart TD
    UI["Next.js 14+ Dashboard (Tailwind, TradingView Charts v5, Recharts)"] --> API["FastAPI Modular Monolith"]
    API --> ORCH["Central Orchestrator (LangGraph StateGraph + interrupt())"]
    ORCH --> INTEL["Intelligence Engine (pandas-ta, sentiment, fundamentals, mf_analysis, monitor)"]
    ORCH --> STRAT["Strategy Engine (valuation, allocation, quantstats, PyPortfolioOpt <=35%, rebalancing)"]
    ORCH --> GUIDE["Guidance Engine (risk quiz, pre-trade validator, AI coach)"]
    ORCH --> EXEC["Execution Engine (idempotent paper broker, MF NAV orders, APScheduler SIP/SWP)"]
    INTEL --> DATA["Market Data Layer (yfinance, Massive, EODHD, mfapi.in, Frankfurter v2, Finnhub/Marketaux)"]
    DATA --> REDIS["Redis 7 Cache"]
    EXEC --> PG["PostgreSQL 16 + pgvector (NUMERIC / Decimal precision)"]
```

### Mandatory Engineering Guarantees
1. **Deterministic Math:** All SIP, Step-Up SIP, Lumpsum, SWP, CAGR, XIRR, portfolio weights, and order totals are computed in Python (`Decimal`, `NumPy`, `Pandas`, `SciPy`). The LLM handles only intent routing and educational narrative.
2. **Decimal Precision:** All monetary columns use SQLAlchemy `Numeric` (`Decimal`) — never floating-point types. Every order stores `original_currency`, `original_amount`, `inr_equivalent`, `exchange_rate_used`, `exchange_identifier`, `status`, and timestamps.
3. **Human-in-the-Loop Authorization:** Agents can only **propose** trades. Execution requires explicit human approval via LangGraph `interrupt()` or the UI approval modal, and execution is idempotent.
4. **Rate-Limit Resilience:** All market data calls are cached in Redis 7 with automatic fallback (e.g., Massive HTTP 429 → EODHD → `yfinance`).

---

## Quick Start (Local Docker Compose)

### 1. Configure Environment
```bash
cp .env.example .env
```

### 2. Start PostgreSQL 16 (`pgvector`), Redis 7, and Backend
```bash
docker compose up -d --build
```

### 3. Seed Demo User & Multi-Currency Portfolio
```bash
docker compose exec backend python scripts/seed.py
```
Demo credentials: `demo@wealthflow.local` / `demo1234`

### 4. Start Frontend Dashboard
```bash
cd frontend
npm install
npm run dev
```
Open [http://localhost:3000](http://localhost:3000). FastAPI Swagger docs are available at [http://localhost:8000/docs](http://localhost:8000/docs).

---

## LLM Configuration (Ollama Local or Gemini)

### Option A: Local Ollama (Default)
1. Install [Ollama](https://ollama.com/) on your machine and pull `llama3.1:8b`:
   ```bash
   ollama pull llama3.1:8b
   ```
2. Ensure `.env` has:
   ```env
   LLM_PROVIDER=ollama
   OLLAMA_BASE_URL=http://localhost:11434
   OLLAMA_MODEL=llama3.1:8b
   ```

### Option B: Google Gemini
Set in `.env`:
```env
LLM_PROVIDER=gemini
GOOGLE_API_KEY=your_gemini_api_key
GEMINI_MODEL=gemini-2.0-flash
```

---

## Running Tests

```bash
cd backend
pytest -v
```
Tests cover:
- Deterministic Decimal calculators (`test_calculators.py`)
- Pre-trade risk & concentration validators (`test_validator.py`)
- LangGraph `interrupt()` approval workflow & idempotent paper execution (`test_workflows_and_execution.py`)
- Market data HTTP 429 rate-limit fallback & Redis caching (`test_market_fallback.py`)
