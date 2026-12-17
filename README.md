# AI-Powered SQL Analytics Assistant

Ask questions about a supply chain database in plain English. The app writes SQL with an LLM, validates it, runs it read-only on MySQL, then shows a table, a chart and a short explanation.

**Stack:** React, TypeScript, Tailwind CSS, Recharts, FastAPI, SQLAlchemy, MySQL 8, sqlglot, Gemini API (Groq as fallback), SQLite for history

## Features
- Natural language to MySQL, with the prompt built from the live database schema
- Safe execution: one read-only SELECT, known tables only, enforced row limit
- Results as a table, an automatic bar or line chart, and an AI-written summary that may only use the returned numbers
- One automatic repair attempt when a generated query fails, using the exact database error
- Query history, including failed attempts
- Sample supply chain database: suppliers, products, inventory, orders and shipments (generated with a fixed seed)
- Per-IP rate limiting, input validation and LLM provider fallback

```mermaid
flowchart LR
  UI[React] -->|question| API[FastAPI]
  API -->|schema + question| LLM[Gemini, Groq fallback]
  LLM -->|SQL| V{Validate with sqlglot}
  V -->|unsafe or failed: retry once with the error| LLM
  V -->|safe SELECT| DB[(MySQL, SELECT-only user, timeout)]
  DB -->|rows| API -->|table, chart, insight| UI
```

## Safety layers
1. The prompt contains the schema and treats the question as untrusted text.
2. `sqlglot` parses the SQL: exactly one SELECT, known tables only, blocked functions (`SLEEP`, `LOAD_FILE`...), forced `LIMIT`.
3. The database user only has `SELECT`; sessions are `READ ONLY` with a 5 second execution limit.
4. Result rows sent for the explanation are marked as data, not instructions.

## Run locally
You need Python 3.12, Node 22, MySQL 8 and a free Gemini API key.

**1. Database (macOS with Homebrew):**
```
brew install mysql && brew services start mysql
mysql -u root -e "CREATE DATABASE IF NOT EXISTS supply; CREATE USER IF NOT EXISTS 'admin'@'%' IDENTIFIED BY 'adminpw'; CREATE USER IF NOT EXISTS 'reader'@'%' IDENTIFIED BY 'readpw'; GRANT ALL ON supply.* TO 'admin'@'%'; GRANT SELECT ON supply.* TO 'reader'@'%'; FLUSH PRIVILEGES;"
```
The `admin` user only seeds the data. The app itself connects as `reader`, which cannot write.

**2. Backend (terminal 1):**
```
cd backend
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp ../.env.example .env        # then add GOOGLE_API_KEY
python -m app.seed
uvicorn app.main:app --reload
```

**3. Frontend (terminal 2):**
```
cd frontend
npm ci
npm run dev
```
Open http://localhost:5173.

**With Docker:** `cp .env.example .env`, add `GOOGLE_API_KEY`, then `docker compose up --build` and open http://localhost:8000.

## API (docs at /docs)
| Method | Path | Purpose |
|---|---|---|
| POST | /api/query | `{question}` returns SQL, columns, rows, chart type and insight |
| GET | /api/schema | Schema given to the model |
| GET | /api/history | Last 20 questions |

## Tests
`cd backend && python -m pytest` needs the seeded MySQL (CI starts one). The tests use a scripted stand-in for the LLM but a real database and real permissions. They cover:
- 13 kinds of unsafe SQL (DROP, DELETE, multiple statements, system tables, `SLEEP`, `INTO OUTFILE`...)
- a write attempt blocked by the read-only database user
- cancellation of a slow query
- error recovery, provider failure, rate limiting and date ordering of time series

## Evaluation (optional)
`python -m evals.run` asks 7 questions with your real API key and compares the generated query's results with reference SQL (execution accuracy). Run it yourself to get a number.

## Limitations
- No user accounts or authentication: do not expose publicly as is.
- Dialect and schema are fixed to MySQL and this sample data.
- The model can write valid but wrong SQL: check the "SQL used" panel.
- Chart type is a simple rule (two columns, second numeric).
- Rate limiting is in-memory and single-instance.
- Free LLM tiers may use prompts for training.
