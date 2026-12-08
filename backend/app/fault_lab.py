"""Local simulation only: override incoming sensor samples for a bounded interval."""
from time import monotonic
from .diagnostics import BASELINES

active = {}
DEVICES = {**BASELINES, 'serial-05': (55, 1.2)}

def start(device, scenario, duration):
    active[device] = (scenario, monotonic() + duration)

def snapshot():
    return {k: {'scenario': v[0], 'remaining': round(v[1]-monotonic(), 1)} for k,v in active.items() if v[1]>monotonic()}

def apply(reading):
    entry = active.get(reading.machine_id)
    if not entry:
        return reading
    scenario, until = entry
    if monotonic() >= until:
        active.pop(reading.machine_id, None)
        return reading
    temp, vib = DEVICES[reading.machine_id]
    return reading.model_copy(update={'temperature_c': temp + (15 if scenario in ('thermal','combined') else 0), 'vibration_mm_s': vib + (3 if scenario in ('vibration','combined') else 0), 'status': 'FAULT'})
