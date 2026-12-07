# ServiceIQ phase 1
Original project license retained. Synthetic diagnostic thresholds and possible causes are illustrative only. No actual hardware or medical device validation.

Extract into a new folder. Use Python 3.12+ on Windows. In three PowerShell terminals from the extracted project root:

1. `cd backend`; `python -m pip install -r requirements.txt`; `python run.py`
2. `cd backend`; `python simulator/simulate.py`
3. `cd frontend`; `npm install`; `npm run dev`

Open the URL printed by Vite (usually http://localhost:5173). Diagnostic API: http://localhost:8000/api/diagnostics. Stop any old backend/broker first to avoid port conflicts. Use the same Python interpreter for both backend terminals.

Tests from backend: `python -m pip install pytest`; `python -m pytest -q`.
The 10,000-sample test exercises the diagnostic engine directly, not end-to-end MQTT throughput. Data is in memory and lost on restart. PostgreSQL, PySerial and fault isolation benchmarking are future phases. Frontend build and live MQTT integration not verified in this environment.
