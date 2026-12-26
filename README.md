# TwinMind AI (Phase 1: data foundation)

All data is synthetic. Forecasting, simulation and chat are not built yet.

## Run (Windows PowerShell, Python 3.11+)
```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
cd backend
..\.venv\Scripts\python.exe -m app.generate
..\.venv\Scripts\python.exe -m pytest -q
```
No API key is needed yet. SQLite is the default; for PostgreSQL run `docker compose up -d`
from the project root and switch `DATABASE_URL` in `.env`.

## Phase 2: ML models (from `backend`)
```powershell
..\.venv\Scripts\python.exe -m pip install -r ..\requirements.txt
..\.venv\Scripts\python.exe -m app.ml.train
```

## Phase 3: what-if scenarios (from `backend`, after training)
```powershell
..\.venv\Scripts\python.exe -m app.twin.cli --price 10 --marketing -15
```

## Phase 4: uncertainty and comparison (from `backend`)
```powershell
..\.venv\Scripts\python.exe -m app.simulation.cli --prices 5 10 15
```

## Phase 5: chat agent (from `backend`, needs GEMINI_API_KEY in .env)
```powershell
..\.venv\Scripts\python.exe -m pip install -r ..\requirements.txt
..\.venv\Scripts\python.exe -m app.agent.cli
```

## Phase 6: web app (two PowerShell windows)
```powershell
# Window 1, from backend
..\.venv\Scripts\python.exe -m uvicorn app.api.main:app --port 8000
# Window 2, from frontend
npm.cmd install
npm.cmd run dev
```
