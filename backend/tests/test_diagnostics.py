from datetime import datetime, timezone, timedelta
from app.models import TelemetryReading
from app.diagnostics import DiagnosticEngine

def test_correlation_and_recovery():
    d = DiagnosticEngine()
    start = datetime.now(timezone.utc)
    def reading(n, temp, vib):
        return TelemetryReading(machine_id='press-01', timestamp=start+timedelta(seconds=n), temperature_c=temp, vibration_mm_s=vib, cycle_count=n)
    d.ingest(reading(0, 72, 1.8))
    assert d.active['press-01']['code'] == 'D101'
    d.ingest(reading(1, 62, 4))
    assert d.active['press-01']['code'] == 'D103'
    d.ingest(reading(2, 62, 1.8))
    assert not d.active
    assert len(d.incidents) == 2

def test_10000_samples():
    d = DiagnosticEngine()
    start = datetime.now(timezone.utc)
    for n in range(10000):
        d.ingest(TelemetryReading(machine_id='press-01', timestamp=start+timedelta(seconds=n), temperature_c=75 if n%10<3 else 62, vibration_mm_s=4 if n%10<3 else 1.8, cycle_count=n))
    assert d.processed == 10000
    assert len(d.incidents) <= 500
    assert len(d.events) <= 1000
