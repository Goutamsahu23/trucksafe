
import {
    describe,
    expect,
    it,
  } from 'vitest'
  
  import type {
    RouteAnalysisResponse,
    RouteAnalysisRequest,
    AnalyzedRoute,
  } from '../types/api.types'
  
  import {
    getRecommendedRoute,
    hasRecommendation,
    getFastestEligibleRoute,
    getAdditionalTravelTime,
    formatTravelDuration,
    formatProcessingTime,
    createCorridorRequest,
  } from './analysis'
  
  
  function makeRoute(
    id: string,
    duration: number,
    eligible = true,
  ): AnalyzedRoute {
  
    // Partial fixture containing only fields
    // consumed by the utility functions.
  
    return {
      id,
  
      name: id,
  
      duration_seconds: duration,
  
      risk_summary: {
        eligible_for_recommendation: eligible,
      },
  
      recommendation: {
        exclusion_reasons: eligible
          ? []
          : [
              'Route contains a no-travel condition.',
            ],
      },
    } as AnalyzedRoute
  }
  
  
  function makeAnalysis(
    recommendedRouteId: string | null = 'route_2',
  ): RouteAnalysisResponse {
  
    return {
      recommended_route_id: recommendedRouteId,
  
      eligible_route_count: 2,
  
      routes: [
        makeRoute('route_1', 7200),
  
        makeRoute('route_2', 9000),
  
        makeRoute('route_3', 6000, false),
      ],
    } as RouteAnalysisResponse
  }
  
  
  describe('Analysis utilities', () => {
  
    it('returns the recommended route', () => {
  
      const analysis = makeAnalysis()
  
      expect(
        getRecommendedRoute(analysis)?.id,
      ).toBe('route_2')
    })
  
    it('returns undefined when no route is recommended', () => {
  
      const analysis = makeAnalysis(null)
  
      expect(
        getRecommendedRoute(analysis),
      ).toBeUndefined()
    })
  
    it('handles an invalid recommended route ID', () => {
  
      const analysis = makeAnalysis(
        'missing-route',
      )
  
      expect(
        getRecommendedRoute(analysis),
      ).toBeUndefined()
    })
  
    it('detects an available recommendation', () => {
  
      expect(
        hasRecommendation(
          makeAnalysis(),
        ),
      ).toBe(true)
    })
  
    it('detects no available recommendation', () => {
  
      expect(
        hasRecommendation(
          makeAnalysis(null),
        ),
      ).toBe(false)
    })
  
    it('returns the fastest eligible route', () => {
  
      const analysis = makeAnalysis()
  
      expect(
        getFastestEligibleRoute(analysis)?.id,
      ).toBe('route_1')
    })
  
    it('does not select a faster excluded route', () => {
  
      const analysis = makeAnalysis()
  
      expect(
        getFastestEligibleRoute(analysis)?.id,
      ).not.toBe('route_3')
    })
  
    it('returns undefined when all routes are excluded', () => {
  
      const analysis = {
        ...makeAnalysis(null),
  
        eligible_route_count: 0,
  
        routes: [
          makeRoute(
            'route_1',
            6000,
            false,
          ),
        ],
      }
  
      expect(
        getFastestEligibleRoute(analysis),
      ).toBeUndefined()
    })
  
    it('calculates additional travel time', () => {
  
      expect(
        getAdditionalTravelTime(
          makeAnalysis(),
        ),
      ).toBe(1800)
    })
  
    it('returns null when there is no recommendation', () => {
  
      expect(
        getAdditionalTravelTime(
          makeAnalysis(null),
        ),
      ).toBeNull()
    })
  
    it('formats hours and minutes', () => {
  
      expect(
        formatTravelDuration(9000),
      ).toBe('2h 30m')
    })
  
    it('formats durations below one hour', () => {
  
      expect(
        formatTravelDuration(1800),
      ).toBe('30m')
    })
  
    it('handles invalid travel duration', () => {
  
      expect(
        formatTravelDuration(-1),
      ).toBe('Unavailable')
    })
  
    it('formats processing time in milliseconds', () => {
  
      expect(
        formatProcessingTime(250),
      ).toBe('250ms')
    })
  
    it('formats processing time in seconds', () => {
  
      expect(
        formatProcessingTime(1250),
      ).toBe('1.25s')
    })
  
    it('preserves the submitted inputs for the corridor request', () => {
  
      const request: RouteAnalysisRequest = {
        origin: {
          latitude: 41.8781,
          longitude: -87.6298,
        },
  
        destination: {
          latitude: 42.3314,
          longitude: -83.0458,
        },
  
        departure_time: '2026-01-01T08:00:00Z',
  
        checkpoint_interval_miles: 25,
  
        load_weight_lbs: 45000,
      }
  
      const result = createCorridorRequest(
        request,
      )
  
      expect(result).toEqual(request)
  
      expect(result.origin)
        .not.toBe(request.origin)
  
      expect(result.destination)
        .not.toBe(request.destination)
    })
  
  })
  