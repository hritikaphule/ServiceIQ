"""Demo diagnostic rules; thresholds are synthetic, not equipment specifications."""
from collections import deque
from datetime import timedelta
from uuid import uuid4

BASELINES = {'press-01': (62, 1.8), 'weld-02': (78, 2.4), 'cnc-03': (55, 1.2), 'conveyor-04': (40, .6), 'serial-05': (55, 1.2)}
RULES = {
    'D103': ('Combined thermal and vibration anomaly', 'Possible mechanical overload or friction', ['Inspect recent load changes in the simulator.', 'Compare temperature and vibration trends.', 'Verify both signals return to baseline.']),
    'D101': ('Thermal anomaly', 'Possible cooling or load issue', ['Review temperature trend.', 'Check simulated cooling state.']),
    'D102': ('Vibration anomaly', 'Possible imbalance or mechanical wear', ['Review vibration trend.', 'Inspect simulated mechanical load.']),
    'D100': ('Device-reported warning or fault', 'Cause undetermined', ['Review device status and recent telemetry.']),
}

class DiagnosticEngine:
    def __init__(self):
        self.windows = {}
        self.active = {}
        self.incidents = deque(maxlen=500)
        self.events = deque(maxlen=1000)
        self.processed = 0
        self.last = {}

    def ingest(self, r):
        self.processed += 1
        mid, ts = r.machine_id, r.timestamp
        if mid in self.last and ts <= self.last[mid]:
            return
        self.last[mid] = ts
        window = self.windows.setdefault(mid, deque(maxlen=200))
        window.append(r)
        while window and window[0].timestamp < ts - timedelta(seconds=10):
            window.popleft()
        baseline = BASELINES.get(mid)
        hot = bool(baseline and r.temperature_c >= baseline[0] + 8)
        vib = bool(baseline and r.vibration_mm_s >= baseline[1] + 1.5)
        recent_hot = bool(baseline and any(x.temperature_c >= baseline[0]+8 for x in window))
        recent_vib = bool(baseline and any(x.vibration_mm_s >= baseline[1]+1.5 for x in window))
        code = ('D103' if recent_hot and recent_vib else 'D101' if hot else 'D102' if vib else 'D100') if hot or vib or r.status != 'OK' else None
        current = self.active.get(mid)
        stamp = ts.isoformat()
        if current and current['code'] != code:
            current['resolved_at'] = stamp
            self.incidents.appendleft(current)
            self.events.appendleft({'timestamp': stamp, 'machine_id': mid, 'message': f"Resolved {current['code']}"})
            del self.active[mid]
            current = None
        if code and not current:
            title, cause, steps = RULES[code]
            current = {'id': str(uuid4()), 'machine_id': mid, 'code': code, 'title': title, 'possible_cause': cause, 'steps': steps, 'opened_at': stamp, 'resolved_at': None, 'severity': 'FAULT' if r.status == 'FAULT' else 'WARNING', 'samples': 0}
            self.active[mid] = current
            self.events.appendleft({'timestamp': stamp, 'machine_id': mid, 'message': f'Opened {code}: {title}'})
        if current:
            current['samples'] += 1
            if r.status == 'FAULT': current['severity'] = 'FAULT'

    def snapshot(self):
        return {'processed': self.processed, 'active': list(self.active.values()), 'history': list(self.incidents), 'events': list(self.events)}
