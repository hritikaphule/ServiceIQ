import type { MachineState } from '../types'
import Sparkline from './Sparkline'

const STATUS_COLOR: Record<string, string> = {
  OK: '#22D3C8',
  WARNING: '#FF7A1A',
  FAULT: '#FF4D4F',
}

function formatTime(iso: string): string {
  return new Date(iso).toLocaleTimeString([], { hour12: false })
}

export default function MachineCard({ id, state }: { id: string; state: MachineState }) {
  const { latest, history } = state
  const color = STATUS_COLOR[latest.status] ?? STATUS_COLOR.OK

  return (
    <div className={`machine-card status-${latest.status.toLowerCase()}`}>
      <div className="machine-card__header">
        <span className="machine-card__id">{id}</span>
        <span className="machine-card__status" style={{ color }}>
          ● {latest.status}
        </span>
      </div>

      <div className="machine-card__metrics">
        <div>
          <div className="metric-label">TEMP</div>
          <div className="metric-value">{latest.temperature_c.toFixed(1)}°C</div>
        </div>
        <div>
          <div className="metric-label">VIBRATION</div>
          <div className="metric-value">{latest.vibration_mm_s.toFixed(2)} mm/s</div>
        </div>
        <div>
          <div className="metric-label">CYCLES</div>
          <div className="metric-value">{latest.cycle_count}</div>
        </div>
      </div>

      <div className="machine-card__chart">
        <Sparkline values={history.map((r) => r.temperature_c)} color={color} />
      </div>

      <div className="machine-card__footer">Updated {formatTime(latest.timestamp)}</div>
    </div>
  )
}
