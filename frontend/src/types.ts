export type MachineStatus = 'OK' | 'WARNING' | 'FAULT'

export interface TelemetryReading {
  machine_id: string
  timestamp: string
  temperature_c: number
  vibration_mm_s: number
  cycle_count: number
  status: MachineStatus
}

export interface MachineState {
  latest: TelemetryReading
  history: TelemetryReading[]
}

export type MachinesSnapshot = Record<string, MachineState>

export type ServerMessage =
  | { type: 'snapshot'; data: MachinesSnapshot; diagnostics?: Diagnostics }
  | { type: 'telemetry'; data: TelemetryReading; diagnostics?: Diagnostics }

export interface Incident { id: string; machine_id: string; code: string; title: string; possible_cause: string; steps: string[]; opened_at: string; resolved_at: string | null; severity: MachineStatus; samples: number }
export interface Diagnostics { processed: number; active: Incident[]; history: Incident[]; events: {timestamp: string; machine_id: string; message: string}[] }
