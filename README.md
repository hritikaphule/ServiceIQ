# PLC Telemetry Dashboard

A real-time dashboard for factory-floor telemetry: machine readings are published over **MQTT**
(the protocol PLCs and assembly equipment actually speak), consumed by a **FastAPI** backend, and
pushed to a **React** front end over a WebSocket as they arrive.

A simulator stands in for real PLC/OPC-UA traffic so the whole pipeline runs without any physical
hardware — but the transport, the message format, and the backend are the same shape you'd point
at a real Siemens/Omron/Allen-Bradley line.

```
 simulator            MQTT broker             FastAPI backend            React front end
┌───────────┐        ┌────────────┐        ┌───────────────────┐       ┌─────────────────┐
│ 4 machines│ ──────▶│  mosquitto │──────▶ │ MQTT subscriber    │──WS──▶│ Live dashboard  │
│ (fake PLC │ publish│ (or the    │subscribe│ → in-memory store  │       │  cards + charts │
│ telemetry)│        │  embedded  │        │ → REST + WebSocket │       │                 │
└───────────┘        │  broker)   │        └───────────────────┘       └─────────────────┘
                      └────────────┘
```

## Quick start (no Docker)

Three terminals:

```bash
# 1. Backend — also starts an embedded MQTT broker on :1883, no external broker needed
cd backend
python -m venv .venv && .venv/Scripts/activate   # or source .venv/bin/activate on macOS/Linux
pip install -r requirements.txt
python run.py

# 2. Simulator — publishes synthetic telemetry for 4 machines
cd backend
python simulator/simulate.py

# 3. Frontend
cd frontend
npm install
npm run dev
```

Open the printed Vite URL (usually http://localhost:5173). You should see four machine cards
updating live, with an occasional simulated fault/warning.

## Quick start (Docker Compose)

```bash
docker compose up --build
cd frontend && npm install && npm run dev
```

This runs a real Mosquitto broker plus the backend and simulator as separate containers
(`MQTT_EMBED_BROKER=false`, `MQTT_BROKER_HOST=mosquitto`) — closer to how you'd actually deploy
this. The frontend still runs locally via Vite; there's no reason to containerize a dev server.

## Why an embedded broker for local dev?

Local dev normally means installing and running a separate MQTT broker (Mosquitto, etc.) before
any of this code even starts. Requiring that just to poke at the dashboard is friction nobody
wants, so `backend/run.py` spins up a real MQTT broker ([amqtt](https://github.com/Yakifo/amqtt),
pure Python) in-process when `MQTT_EMBED_BROKER` isn't explicitly disabled. It's the same MQTT
protocol either way — the simulator and the subscriber don't know or care whether they're talking
to the embedded broker or a real Mosquitto instance.

**Windows-specific note:** MQTT client/broker libraries need a selector-based event loop
(`add_reader`/`add_writer` support), but both uvicorn and Python's own `asyncio.run()` default to
a Proactor loop on Windows. `run.py` and `simulator/simulate.py` both explicitly request a
`SelectorEventLoop` via `asyncio.run(..., loop_factory=...)` to work around this — it's a no-op on
Linux/macOS, which don't have this split.

## Project layout

```
backend/
  app/
    main.py          FastAPI app: REST endpoints + WebSocket
    mqtt_client.py    Embedded broker + MQTT subscriber
    state.py          In-memory latest-value + history store, WebSocket fan-out
    models.py         Pydantic TelemetryReading model
    config.py         Env-driven settings
  simulator/
    simulate.py       Publishes synthetic telemetry over MQTT
  run.py              Entry point (see the Windows note above)
frontend/
  src/
    hooks/useTelemetrySocket.ts   WebSocket client, keeps a rolling history per machine
    components/MachineCard.tsx    Status + metrics + sparkline for one machine
    components/Sparkline.tsx      Small hand-rolled inline-SVG line chart
mosquitto/config/     Config for the real-broker (Docker Compose) path
```

## API

- `GET /api/health` — liveness check
- `GET /api/machines` — snapshot of every known machine (latest reading + recent history)
- `GET /api/machines/{id}/history` — recent history for one machine
- `WS /ws` — on connect, sends `{"type": "snapshot", "data": {...}}` once, then
  `{"type": "telemetry", "data": {...}}` for every new reading as it arrives

## Tech stack

Python, FastAPI, Pydantic, `aiomqtt`, `amqtt` (embedded broker), Eclipse Mosquitto (Docker path),
React, TypeScript, Vite, Docker Compose.

## License

MIT — see [LICENSE](LICENSE).
