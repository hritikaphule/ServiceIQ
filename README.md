# ServiceIQ — Device Diagnostics & Service Console

ServiceIQ is a full-stack equipment monitoring and diagnostic platform for simulated industrial devices. It combines real-time telemetry ingestion, rule-based fault correlation, historical incident tracking, serial communication diagnostics, and guided troubleshooting in a single service console.

The project extends an existing MIT-licensed PLC telemetry dashboard into a diagnostic and service engineering environment. No physical equipment is required.

## Application screenshots

### Equipment health overview
Live equipment status, sensor trends, active diagnostics, and recent fault activity.

![Equipment health overview](screenshots/overview.png)

### Device monitoring
Individual equipment telemetry, including temperature, vibration, and cycle counts.

![Device monitoring](screenshots/devices.png)

### Diagnostics and guided troubleshooting
Diagnostic codes, correlated anomalies, incident details, and troubleshooting guidance.

![Diagnostics](screenshots/diagnostics.png)

### Operational logs
Equipment events and diagnostic activity for investigating faults.

![Operational logs](screenshots/logs.png)

## Features

- **Live equipment monitoring:** temperature, vibration, cycle counts, device status, and rolling trend charts streamed over WebSockets.
- **Diagnostic engine:** device-specific baselines, thermal and vibration anomaly correlation, diagnostic codes, incident opening and resolution, and suggested troubleshooting steps.
- **Persistent storage:** asynchronous PostgreSQL integration with indexed telemetry and incident history, diagnostic checkpoints, and state restoration on restart.
- **Serial communication:** PySerial packet ingestion, CRC32 checksum validation, timeout and malformed-packet reporting, and software loopback simulation with intentionally corrupted packets.
- **Fault Lab:** inject temporary thermal, vibration, or combined anomalies into synthetic device readings to exercise diagnostic workflows.
- **Benchmark Lab:** compare manual and guided diagnosis across 12 randomized synthetic scenarios; measure accuracy and median correct-response time and export JSON reports.
- **Load testing:** publish 10,000 MQTT events and verify archived cycle IDs for completeness and duplication.

## Architecture

```mermaid
flowchart TD
    A[PLC telemetry simulator] -->|MQTT| B[Embedded MQTT broker or Mosquitto]
    B --> C[FastAPI ingestion]
    S[Serial loopback or serial port] --> P[PySerial and CRC32 validation]
    P --> C
    F[Fault Lab overrides] --> C
    C --> D[Telemetry store and diagnostic engine]
    D --> E[(PostgreSQL)]
    E -->|Restore and archive queries| D
    D --> G[REST API and WebSockets]
    G --> H[React and TypeScript service console]
    H --> F
    H --- I[Client-side Benchmark Lab]
```

The simulator publishes readings to `plant/{machine_id}/telemetry`. The backend validates incoming data, correlates sensor anomalies, maintains recent device state, persists records when PostgreSQL is configured, and broadcasts updates to the frontend. The serial path feeds validated readings into the same store.

## Technology stack

| Layer | Technologies |
| --- | --- |
| Frontend | React, TypeScript, Vite, CSS |
| Backend | Python 3.12, FastAPI, Uvicorn, Pydantic, asyncio |
| Messaging | MQTT, aiomqtt, amqtt, Eclipse Mosquitto, WebSockets |
| Database | PostgreSQL 16, SQLAlchemy asyncio, asyncpg |
| Device communication | PySerial, CRC32 |
| Testing and infrastructure | Pytest, Docker Compose, custom benchmark script |

## Measured performance

A controlled local benchmark using synthetic healthy telemetry, MQTT QoS 1, and PostgreSQL produced the following results:

| Metric | Result |
| --- | ---: |
| Published events | 10,000 |
| Verified archived events | 10,000 |
| Unique cycle IDs | 10,000 |
| Missing events | 0 |
| Duplicate events | 0 |
| Publish-to-processing completion time | 171.241 seconds |
| Observed throughput | 58.4 events/sec |

These results describe one local run, not maximum system capacity, per-event latency, fault-classification accuracy, or a general delivery guarantee. Archive verification is performed after the timed interval. The human fault isolation study is implemented but its improvement metric is not yet established.

## Getting started (Windows PowerShell)

Prerequisites: Python 3.12, Node.js 20+ and npm, Docker with Compose, and Git. Run commands from the repository root unless otherwise indicated.

### 1. Start PostgreSQL

```powershell
docker compose up -d postgres
docker compose ps
```

Wait for PostgreSQL to become healthy. The local database is exposed on port 5433. Do not run the Compose backend or Mosquitto simultaneously with the local embedded-broker backend.

### 2. Start the backend (terminal 1)

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pip install greenlet
$env:DATABASE_URL="postgresql+asyncpg://serviceiq:serviceiq_dev@localhost:5433/serviceiq"
$env:SERIAL_PORT="loop://"
$env:MQTT_EMBED_BROKER="true"
python run.py
```

The backend starts on port 8000 and includes an embedded MQTT broker on port 1883. The credentials above are local demonstration defaults only. Omit `DATABASE_URL` for in-memory mode and unset `SERIAL_PORT` to disable serial ingestion. On Windows, use `run.py` rather than launching Uvicorn directly because the MQTT libraries require a selector-based event loop.

### 3. Start the PLC simulator (terminal 2, from root)

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
python simulator/simulate.py
```

### 4. Start the frontend (terminal 3, from root)

```powershell
cd frontend
npm install
npm run dev
```

Open [the dashboard](http://localhost:5173), [API documentation](http://localhost:8000/docs), or [the health endpoint](http://localhost:8000/api/health). The health endpoint should report PostgreSQL storage when configured.

Alternatively, stop the local backend and simulator and use `docker compose up --build` from the root to run Mosquitto, PostgreSQL, backend and simulator in containers. Run the frontend separately as above. Serial loopback is not enabled by default in the Compose configuration.

## Diagnostic codes

| Code | Condition |
| --- | --- |
| D100 | Device-reported warning or fault |
| D101 | Thermal anomaly |
| D102 | Vibration anomaly |
| D103 | Combined thermal and vibration anomaly |
| D201 | Serial communication failure after connection |
| D202 | Serial read timeout |
| D203 | Checksum mismatch |
| D204 | Invalid serial packet |
| D205 | Serial connection failure |

Suggested causes are rule-based hypotheses for synthetic scenarios, not verified physical root causes.

## API reference

| Method | Endpoint | Purpose |
| --- | --- | --- |
| GET | `/api/health` | Service and storage status |
| GET | `/api/machines` | Latest readings and recent history |
| GET | `/api/machines/{machine_id}/history` | Device history |
| GET | `/api/diagnostics` | Diagnostic state and incident history |
| GET | `/api/archive/telemetry` | Archived telemetry |
| GET | `/api/archive/incidents` | Archived incidents |
| GET | `/api/serial` | Serial status and error events |
| GET | `/api/fault-lab` | Active simulation overrides |
| POST | `/api/fault-lab` | Start a synthetic fault override |
| DELETE | `/api/fault-lab/{device}` | Clear an override |
| WS | `/ws` | Initial snapshot and live updates |

Archive endpoints support `machine_id`, `limit` (up to 500), and `offset` query parameters.

## Testing and benchmarking

From `backend` with the virtual environment activated:

```powershell
python -m pip install pytest
python -m pytest -v
```

From `frontend`:

```powershell
npm run build
```

### Reproduce the load benchmark

Stop the backend and all simulators, close dashboard tabs, and keep PostgreSQL running. From the root, create a dedicated database with a new, unused name:

```powershell
docker compose exec postgres createdb -U serviceiq serviceiq_benchmark_01
```

From `backend`, activate the virtual environment and start the isolated backend:

```powershell
$env:DATABASE_URL="postgresql+asyncpg://serviceiq:serviceiq_dev@localhost:5433/serviceiq_benchmark_01"
Remove-Item Env:SERIAL_PORT -ErrorAction SilentlyContinue
$env:MQTT_EMBED_BROKER="true"
python run.py
```

Wait for the MQTT subscriber to connect. In another activated backend terminal:

```powershell
python benchmark.py --events 10000
```

The script saves `benchmark-results.json`. It requires an empty machine store, so use a fresh benchmark database for each run. Preserve the report before rerunning because the script overwrites it. Never delete the normal application database to run a benchmark. Restore the normal database URL and serial configuration afterward.

### Fault isolation study

Open **Benchmark Lab**, start a study, and complete six manual and six guided scenarios. Select the diagnostic code and next action for each scenario. The interface reports accuracy and median time for correct responses, and calculates percentage time reduction after completion. Export the JSON report before navigating away or refreshing.

Guided hints are precomputed from scenario labels rather than generated by the live diagnostic engine. This is a synthetic usability pilot; a single participant cannot establish a general troubleshooting improvement.

## Repository structure

```text
backend/
  app/
    main.py          REST and WebSocket endpoints
    mqtt_client.py   MQTT broker and subscriber
    state.py         Telemetry store and live updates
    diagnostics.py   Fault correlation and incident lifecycle
    database.py      PostgreSQL persistence
    serial_link.py   Serial packet validation
    fault_lab.py     Synthetic fault overrides
    models.py        Telemetry schema
    config.py        Environment configuration
  simulator/         Synthetic PLC telemetry generator
  tests/             Pytest test suite
  benchmark.py       MQTT ingestion benchmark
  run.py             Backend entry point
  requirements.txt
frontend/
  src/
    App.tsx          Service console
    FaultLab.tsx     Fault simulation interface
    BenchmarkLab.tsx Diagnostic study interface
mosquitto/config/    MQTT broker configuration
screenshots/
  overview.png
  devices.png
  diagnostics.png
  logs.png
README.md
docker-compose.yml
LICENSE
```

## Scope and limitations

ServiceIQ is a local engineering demonstration, not production industrial control or medical-device servicing software. It uses synthetic readings and rule-based diagnostics; physical hardware compatibility, production security, high availability, and general usability improvements have not been validated. The local demo uses permissive CORS and does not provide production authentication or authorization. Do not expose it to untrusted networks or use it to control equipment.

## Attribution and license

Based on the original **PLC Telemetry Dashboard**, copyright (c) 2026 Calvin Estillomo Cabungcal. The original project provides the MQTT telemetry pipeline and live dashboard foundation. ServiceIQ extends that foundation with diagnostics, persistence, serial communication, fault simulation, benchmarking, and an expanded service console.

Distributed under the MIT License. See [LICENSE](LICENSE) for the original copyright notice and license terms.
