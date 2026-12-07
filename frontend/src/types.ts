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
  | { type: 'snapshot'; data: MachinesSnapshot }
  | { type: 'telemetry'; data: TelemetryReading }
