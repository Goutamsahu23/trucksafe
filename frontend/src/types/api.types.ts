export interface HealthResponse {
    status: 'healthy' | 'unhealthy'
    service: string
    version?: string
    database: 'connected' | 'disconnected'
    timestamp: string
  }