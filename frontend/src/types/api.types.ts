
// ======================================================
// Health Check
// ======================================================

export interface HealthResponse {
  status: 'healthy' | 'unhealthy'
  service: string
  version?: string
  database: 'connected' | 'disconnected'
  timestamp: string
}


// ======================================================
// Geocoding
// ======================================================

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


// ======================================================
// Truck Routing
// ======================================================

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


// ======================================================
// Checkpoint Generation and ETA
// ======================================================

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


// ======================================================
// Weather Forecast
// ======================================================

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


// ======================================================
// Risk Calculation
// ======================================================

export type RiskLevel =
  | 'low'
  | 'moderate'
  | 'high'
  | 'severe'
  | 'no_travel'
  | 'unknown'

export type KnownRiskLevel = Exclude<
  RiskLevel,
  'unknown'
>

export type RiskScore = 0 | 1 | 2 | 3 | 4

export interface RiskFactor {
  level: KnownRiskLevel
  score: RiskScore
}

export interface CheckpointRisk {
  available: boolean

  level: RiskLevel
  score: RiskScore | null

  factors: {
    wind: RiskFactor | null
    rain: RiskFactor | null
    snow: RiskFactor | null
    load: RiskFactor | null
  }

  reasons: string[]
  warnings: string[]

  no_travel: boolean
}

export interface RiskCheckpoint
  extends WeatherCheckpoint {
  risk: CheckpointRisk
}

export interface RiskSegment {
  id: string

  start_checkpoint_id: string
  end_checkpoint_id: string

  start_distance_miles: number
  end_distance_miles: number

  distance_miles: number
  distance_meters: number

  risk_level: RiskLevel
  risk_score: RiskScore | null

  weather_complete: boolean
}

export type RiskDistribution = Record<
  RiskLevel,
  number
>

export interface RouteRiskSummary {
  risk_miles: RiskDistribution
  risk_percentages: RiskDistribution

  total_segment_miles: number

  average_risk: number | null
  known_average_risk: number | null

  maximum_risk_score: RiskScore | null
  maximum_risk_level: RiskLevel

  unknown_checkpoint_count: number

  has_no_travel_checkpoint: boolean
  has_no_travel_segment: boolean

  weather_complete: boolean

  eligible_for_recommendation: boolean

  exclusion_reasons: string[]
}

export interface RouteWithRisk
  extends RouteWithWeather {
  checkpoints: RiskCheckpoint[]
  risk_segments: RiskSegment[]
  risk_summary: RouteRiskSummary
}

export interface RouteRiskRequest
  extends RouteWeatherRequest {
  load_weight_lbs: number
}


// ======================================================
// Route Recommendation
// ======================================================

export type RecommendationCriterion =
  | 'severe_miles'
  | 'high_miles'
  | 'average_risk'
  | 'duration_seconds'

export type DecidingCriterion =
  | RecommendationCriterion
  | 'only_eligible_route'
  | 'equal_metrics'

export type RecommendationStatus =
  | 'recommended'
  | 'no_eligible_route'
  | 'no_routes'

export interface RankingMetrics {
  severe_miles: number | null
  high_miles: number | null
  average_risk: number | null
  duration_seconds: number | null
}

export interface RouteRecommendation {
  eligible: boolean
  rank: number | null

  is_recommended: boolean
  is_fastest: boolean

  exclusion_reasons: string[]

  ranking_metrics: RankingMetrics
}

export interface RecommendationCriterionInfo {
  priority: number
  key: RecommendationCriterion
  label: string
}

export interface FastestRouteComparison {
  fastest_route_id: string

  same_as_fastest: boolean
  fastest_route_eligible: boolean

  additional_duration_seconds: number
  additional_duration_minutes: number

  additional_distance_miles: number | null

  severe_miles_saved: number | null
  high_miles_saved: number | null

  average_risk_reduction: number | null
}

export interface RecommendationResult {
  status: RecommendationStatus

  recommended_route_id: string | null
  fastest_route_id: string | null

  eligible_route_count: number
  excluded_route_count: number

  ranked_route_ids: string[]

  criteria: RecommendationCriterionInfo[]

  deciding_criterion: DecidingCriterion | null

  explanation: string

  comparison_with_fastest:
    | FastestRouteComparison
    | null
}

export interface EvaluatedRoute
  extends RouteWithRisk {
  recommendation: RouteRecommendation
}

export interface RouteRiskResponse {
  origin: RouteLocation
  destination: RouteLocation

  departure_time: string

  checkpoint_interval_miles: CheckpointInterval

  load_weight_lbs: number

  route_count: number
  eligible_route_count: number

  recommended_route_id: string | null

  routes: EvaluatedRoute[]

  recommendation: RecommendationResult

  warnings: string[]
}


// ======================================================
// Weather Corridor and Heatmap
// ======================================================

export interface HeatmapPoint {
  id: string
  latitude: number
  longitude: number
}

export interface HeatmapFrame {
  hour: number
  forecast_time: string

  risk_scores: (RiskScore | null)[]

  available_points: number
  missing_points: number

  complete: boolean
}

export interface CorridorGeometry {
  type: 'Polygon' | 'MultiPolygon'

  coordinates: number[][][] | number[][][][]
}

export type WeatherCorridorRequest = RouteRiskRequest | { snapshot: string }

export interface WeatherCorridorResponse {
  origin: RouteLocation
  destination: RouteLocation

  route_count: number

  departure_time: string
  load_weight_lbs: number

  buffer_miles: number
  grid_spacing_miles: number

  point_count: number

  forecast_hours: number
  frame_count: number

  corridor_geometry: CorridorGeometry
  cells: import('geojson').Geometry[]
  forecast_fetched_from: string | null
  forecast_fetched_to: string | null

  points: HeatmapPoint[]
  frames: HeatmapFrame[]

  warnings: string[]
}


// ======================================================
// Complete Route Analysis
// ======================================================

export interface AnalysisMetadata {
  analysis_version: string
  generated_at: string
  processing_time_ms: number
}

export type RouteAnalysisRequest =
  RouteRiskRequest

export type RouteAnalysisRecommendation =
  RecommendationResult

export type AnalyzedRoute =
  EvaluatedRoute

export interface RouteAnalysisResponse
  extends RouteRiskResponse {
  metadata: AnalysisMetadata
  corridor_snapshot: string
}
