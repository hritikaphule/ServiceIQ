from datetime import datetime, timezone, timedelta
import pytest
from app.models import TelemetryReading
from app.diagnostics import DiagnosticEngine, BASELINES

@pytest.mark.parametrize('machine', BASELINES)
@pytest.mark.parametrize('hot,vib,code', [(True,False,'D101'),(False,True,'D102'),(True,True,'D103')])
def test_fault_and_recovery(machine,hot,vib,code):
    engine=DiagnosticEngine(); t,v=BASELINES[machine]; now=datetime.now(timezone.utc)
    r=TelemetryReading(machine_id=machine,timestamp=now,temperature_c=t+15*hot,vibration_mm_s=v+3*vib,cycle_count=1)
    engine.ingest(r)
    assert engine.active[machine]['code']==code
    assert engine.active[machine]['steps']
    engine.ingest(r.model_copy(update=dict(timestamp=now+timedelta(seconds=1),temperature_c=t,vibration_mm_s=v)))
    assert machine not in engine.active
    assert engine.incidents[0]['resolved_at']
