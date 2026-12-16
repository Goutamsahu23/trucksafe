
import type {
    EvaluatedRoute,
    RouteRiskResponse,
  } from '../types/api.types'
  
  export function getRecommendedRoute(
    response: RouteRiskResponse,
  ): EvaluatedRoute | null {
  
    const recommendedId =
      response.recommended_route_id
  
    if (!recommendedId) {
      return null
    }
  
    return (
      response.routes.find(
        route => route.id === recommendedId,
      ) ?? null
    )
  }
  
  export function getFastestRoute(
    response: RouteRiskResponse,
  ): EvaluatedRoute | null {
  
    const fastestId =
      response.recommendation.fastest_route_id
  
    if (!fastestId) {
      return null
    }
  
    return (
      response.routes.find(
        route => route.id === fastestId,
      ) ?? null
    )
  }
  
  export function getRankedRoutes(
    routes: EvaluatedRoute[],
  ): EvaluatedRoute[] {
  
    return [...routes].sort((first, second) => {
  
      const firstRank =
        first.recommendation.rank
        ?? Number.POSITIVE_INFINITY
  
      const secondRank =
        second.recommendation.rank
        ?? Number.POSITIVE_INFINITY
  
      if (firstRank === secondRank) {
        return first.id.localeCompare(second.id)
      }
  
      return firstRank - secondRank
    })
  }
  
  export function getEligibleRoutes(
    routes: EvaluatedRoute[],
  ): EvaluatedRoute[] {
  
    return routes.filter(
      route => route.recommendation.eligible,
    )
  }
  
  export function getExcludedRoutes(
    routes: EvaluatedRoute[],
  ): EvaluatedRoute[] {
  
    return routes.filter(
      route => !route.recommendation.eligible,
    )
  }
  
  export function formatDuration(
    seconds: number,
  ): string {
  
    const totalMinutes = Math.round(
      Math.abs(seconds) / 60,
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
  
  export function formatDurationDifference(
    seconds: number,
  ): string {
  
    if (seconds === 0) {
      return 'No additional time'
    }
  
    const prefix = seconds > 0 ? '+' : '-'
  
    return `${prefix}${formatDuration(seconds)}`
  }
  
  export function formatRiskScore(
    score: number | null,
  ): string {
  
    return score === null
      ? 'Unavailable'
      : score.toFixed(2)
  }
  