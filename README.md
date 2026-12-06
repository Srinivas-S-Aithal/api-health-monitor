# API Health Monitor

A small tool that regularly calls the APIs you register, measures how long they take
to answer, and stores the result so you can see availability and response-time history.

**Stack:** Python, FastAPI, SQLite, Docker

## Run with Docker
```bash
docker compose up --build
```
Open http://localhost:8000/docs for the interactive API page.

## Run without Docker
```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

## Try it
```bash
# 1. register services to monitor
curl -X POST localhost:8000/services -H "Content-Type: application/json" \
     -d '{"name": "Monitor itself", "url": "http://localhost:8000/health"}'
curl -X POST localhost:8000/services -H "Content-Type: application/json" \
     -d '{"name": "Always fails", "url": "https://httpbin.org/status/500"}'
curl -X POST localhost:8000/services -H "Content-Type: application/json" \
     -d '{"name": "Slow API", "url": "https://httpbin.org/delay/2"}'

# 2. check right now (or just wait for the automatic check)
curl -X POST localhost:8000/services/1/check

# 3. look at the results
curl localhost:8000/status
curl localhost:8000/services/1/history
curl localhost:8000/services/1/stats
```
> When the monitor runs inside Docker, `localhost` means the container itself, so
> `http://localhost:8000/health` works for monitoring itself.

## Endpoints
| Method | Path | Purpose |
|---|---|---|
| GET | `/health` | Is the monitor itself alive |
| POST | `/services` | Register an API to monitor |
| GET | `/services` | List monitored APIs |
| DELETE | `/services/{id}` | Stop monitoring an API |
| POST | `/services/{id}/check` | Run a check immediately |
| GET | `/services/{id}/history?limit=20` | Recent check results |
| GET | `/services/{id}/stats` | Uptime % and response times |
| GET | `/status` | Latest status of all services |

## Settings (environment variables)
`CHECK_INTERVAL` (30), `REQUEST_TIMEOUT` (5), `SLOW_THRESHOLD_MS` (1000), `DB_PATH`, `LOG_DIR`

## Tests
```bash
pytest
```
