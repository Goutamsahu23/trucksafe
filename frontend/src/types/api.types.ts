export interface HealthResponse {
    status: 'healthy' | 'unhealthy'
    service: string
    version?: string
    database: 'connected' | 'disconnected'
    timestamp: string
  }


  export interface Location {
    id: string | null
    name: string
    label: string
    latitude: number
    longitude: number
    country: string | null
    region: string | null
    locality: string | null
    postal_code: string | null
    confidence: number | null
  }
  
  export interface GeocodeResponse {
    query: string
    count: number
    results: Location[]
  }