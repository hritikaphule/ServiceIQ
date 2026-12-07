import { useTelemetrySocket } from './hooks/useTelemetrySocket'
import MachineCard from './components/MachineCard'

const API_BASE = import.meta.env.VITE_API_BASE ?? 'http://localhost:8000'

export default function App() {
  const { machines, connected } = useTelemetrySocket(API_BASE)
  const machineIds = Object.keys(machines).sort()

  return (
    <div className="app">
      <header className="app__header">
        <div>
          <h1>PLC Telemetry Dashboard</h1>
          <p className="app__subtitle">
            Live machine telemetry streamed over MQTT into FastAPI, pushed here over WebSockets.
          </p>
        </div>
        <div className={`connection-badge ${connected ? 'connection-badge--up' : 'connection-badge--down'}`}>
          ● {connected ? 'LIVE' : 'RECONNECTING'}
        </div>
      </header>

      {machineIds.length === 0 ? (
        <p className="app__empty">
          Waiting for telemetry — is the simulator running? (<code>python simulator/simulate.py</code>)
        </p>
      ) : (
        <div className="machine-grid">
          {machineIds.map((id) => (
            <MachineCard key={id} id={id} state={machines[id]} />
          ))}
        </div>
      )}
    </div>
  )
}
