# AI-Powered SQL Analytics Assistant

Ask questions about a supply chain database in plain English. The app writes SQL, checks it, runs it read-only, then shows a table, a chart and a short explanation.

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
1. The prompt gives the schema read from `information_schema` and treats the question as untrusted.
2. `sqlglot` parses the SQL: one SELECT only, known tables only, blocked functions (`SLEEP`, `LOAD_FILE`...), forced `LIMIT`.
3. The database user only has `SELECT`; sessions are `READ ONLY` with a 5 s execution limit.
4. Result rows sent for the explanation are wrapped as data, and the explanation may use only those numbers.

## Run
    cp .env.example .env      # add an API key
    docker compose up --build # http://localhost:8000
Sample data: suppliers, products, inventory, orders, shipments (generated with a fixed seed by `python -m app.seed`).

## API (docs at /docs)
| Method | Path | Purpose |
|---|---|---|
| POST | /api/query | `{question}` → SQL, columns, rows, chart type, insight |
| GET | /api/schema | Schema given to the model |
| GET | /api/history | Last 20 questions |

## Test and evaluate
`cd backend && python -m pytest` needs the seeded MySQL (CI starts one). It uses a scripted LLM stand-in, a real database and real permissions.
`python -m evals.run` measures execution accuracy: generated SQL vs reference SQL results, with your real API key.

## Limitations
- No user accounts or authentication: do not expose publicly as is.
- Dialect and schema are fixed to MySQL and this sample data.
- The model can write valid but wrong SQL: always check the "SQL used" panel.
- Chart type is a simple rule (two columns, second numeric).
- In-memory rate limit; free LLM tiers may use prompts for training.
