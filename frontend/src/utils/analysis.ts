
import type {
    RouteAnalysisResponse,
    AnalyzedRoute,
    RouteAnalysisRequest,
    WeatherCorridorRequest,
  } from '../types/api.types'
  
  
  export function getRecommendedRoute(
    analysis: RouteAnalysisResponse,
  ): AnalyzedRoute | undefined {
  
    if (!analysis.recommended_route_id) {
      return undefined
    }
  
    return analysis.routes.find(
      route =>
        route.id === analysis.recommended_route_id,
    )
  }
  
  
  export function hasRecommendation(
    analysis: RouteAnalysisResponse,
  ): boolean {
  
    return (
      analysis.eligible_route_count > 0 &&
      getRecommendedRoute(analysis) !== undefined
    )
  }
  
  
  export function getFastestEligibleRoute(
    analysis: RouteAnalysisResponse,
  ): AnalyzedRoute | undefined {
  
    const eligibleRoutes = analysis.routes.filter(
      route =>
        route.risk_summary
          .eligible_for_recommendation &&
  
        route.recommendation
          .exclusion_reasons.length === 0,
    )
  
    return [...eligibleRoutes].sort(
      (first, second) =>
  
        first.duration_seconds -
        second.duration_seconds ||
  
        first.id.localeCompare(second.id),
    )[0]
  }
  
  
  export function getAdditionalTravelTime(
    analysis: RouteAnalysisResponse,
  ): number | null {
  
    const recommended = (
      getRecommendedRoute(analysis)
    )
  
    const fastest = (
      getFastestEligibleRoute(analysis)
    )
  
    if (!recommended || !fastest) {
      return null
    }
  
    return Math.max(
      0,
  
      recommended.duration_seconds -
      fastest.duration_seconds,
    )
  }
  
  
  export function formatTravelDuration(
    durationSeconds: number,
  ): string {
  
    if (
      !Number.isFinite(durationSeconds) ||
      durationSeconds < 0
    ) {
      return 'Unavailable'
    }
  
    const totalMinutes = Math.round(
      durationSeconds / 60,
    )
  
    const hours = Math.floor(
      totalMinutes / 60,
    )
  
    const minutes = totalMinutes % 60
  
    if (hours === 0) {
      return `${minutes}m`
    }
  
    return `${hours}h ${minutes}m`
  }
  
  
  export function formatProcessingTime(
    milliseconds: number,
  ): string {
  
    if (
      !Number.isFinite(milliseconds) ||
      milliseconds < 0
    ) {
      return 'Unavailable'
    }
  
    if (milliseconds < 1000) {
      return `${Math.round(milliseconds)}ms`
    }
  
    return `${(milliseconds / 1000).toFixed(2)}s`
  }
  
  
  export function createCorridorRequest(
    request: RouteAnalysisRequest,
  ): WeatherCorridorRequest {
  
    return {
      origin: {
        ...request.origin,
      },
  
      destination: {
        ...request.destination,
      },
  
      departure_time: request.departure_time,
  
      checkpoint_interval_miles:
        request.checkpoint_interval_miles,
  
      load_weight_lbs:
        request.load_weight_lbs,
    }
  }
  