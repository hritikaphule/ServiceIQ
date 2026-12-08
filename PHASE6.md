# Benchmark (isolated local database)
Stop backend, MQTT simulator and close dashboard tabs. Keep PostgreSQL running. From project root create a NEW database (if it exists choose a new name; do not reuse or delete your normal database):

    docker compose exec postgres createdb -U serviceiq serviceiq_benchmark

In backend terminal with virtual environment activated:

    $env:DATABASE_URL="postgresql+asyncpg://serviceiq:serviceiq_dev@localhost:5433/serviceiq_benchmark"
    Remove-Item Env:SERIAL_PORT -ErrorAction SilentlyContinue
    python run.py

Wait until MQTT subscriber connects. In another terminal in backend with virtual environment activated:

    python -m pip install pytest
    python -m pytest -v
    python benchmark.py --events 10000

The benchmark publishes QoS 1 MQTT samples, waits for diagnostic count, and verifies every cycle ID via PostgreSQL archive API. It measures wall-clock publish-to-processing completion, not per-event latency or human fault isolation. A fresh database is required for each run. No normal project data is deleted. Restore your usual DATABASE_URL and SERIAL_PORT after stopping benchmark backend.

Human benchmark: use Fault Lab to prepare matched fault scenarios, randomly alternate raw sensor view and guided diagnostics, time from scenario presentation to correct fault classification and proposed troubleshooting step, record incorrect answers separately. Use multiple participants if possible and report sample size, median times, accuracy and percentage reduction (manual median minus guided median divided by manual median times 100). Do not claim 40% unless measured. Synthetic faults are not validated real hardware failures.
