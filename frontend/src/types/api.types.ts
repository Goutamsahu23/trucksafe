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



export interface RouteLocation {
  label?: string
  latitude: number
  longitude: number
}

export interface RouteGenerateRequest {
  origin: RouteLocation
  destination: RouteLocation
}

export type GeoJSONCoordinate = [
  longitude: number,
  latitude: number,
]

export interface RouteGeometry {
  type: 'LineString'
  coordinates: GeoJSONCoordinate[]
}

export interface RouteStep {
  distance_meters: number
  duration_seconds: number
  instruction: string
  name: string
  way_points: number[]
}

export interface TruckRoute {
  id: string
  name: string
  distance_meters: number
  distance_miles: number
  duration_seconds: number
  duration_formatted: string
  geometry: RouteGeometry
  steps: RouteStep[]
}

export interface RouteGenerateResponse {
  origin: RouteLocation
  destination: RouteLocation
  route_count: number
  routes: TruckRoute[]
  warnings: string[]
}



export type CheckpointInterval = 10 | 25 | 50

export type CheckpointType =
  | 'origin'
  | 'intermediate'
  | 'destination'

export type ETAMethod =
  | 'route_steps'
  | 'distance_proportional'

export interface Checkpoint {
  id: string
  index: number
  type: CheckpointType

  latitude: number
  longitude: number

  distance_meters: number
  distance_miles: number

  segment_distance_meters: number
  segment_distance_miles: number

  elapsed_seconds: number
  eta: string
}

export interface CheckpointRequest
  extends RouteGenerateRequest {
  departure_time: string
  checkpoint_interval_miles?: CheckpointInterval
}

export interface RouteWithCheckpoints
  extends TruckRoute {
  checkpoint_interval_miles: CheckpointInterval
  checkpoint_count: number
  eta_method: ETAMethod
  departure_time: string
  arrival_time: string
  checkpoints: Checkpoint[]
}

export interface CheckpointResponse {
  origin: RouteLocation
  destination: RouteLocation
  checkpoint_interval_miles: CheckpointInterval
  route_count: number
  routes: RouteWithCheckpoints[]
  warnings: string[]
}



export interface CheckpointWeather {
  available: boolean

  reason: string | null

  wind_speed_mph: number | null

  wind_gusts_mph: number | null

  rainfall_inches_per_hour: number | null

  snowfall_inches_per_hour: number | null

  temperature_celsius: number | null

  temperature_fahrenheit: number | null

  weather_code: number | null

  forecast_time: string | null

  fetched_at: string | null
}

export interface WeatherCheckpoint
  extends Checkpoint {
  weather: CheckpointWeather
}

export interface WeatherCoverage {
  total_checkpoints: number

  available_checkpoints: number

  missing_checkpoints: number

  coverage_percentage: number

  complete: boolean
}

export interface RouteWithWeather
  extends RouteWithCheckpoints {
  checkpoints: WeatherCheckpoint[]

  weather_coverage: WeatherCoverage
}

export type RouteWeatherRequest =
  CheckpointRequest

export interface RouteWeatherResponse {
  origin: RouteLocation

  destination: RouteLocation

  checkpoint_interval_miles: CheckpointInterval

  route_count: number

  routes: RouteWithWeather[]

  warnings: string[]
}
