import {
    describe,
    expect,
    it,
  } from 'vitest'
  
  import {
    formatDuration,
    formatDurationDifference,
    formatRiskScore,
    getRankedRoutes,
    getEligibleRoutes,
    getExcludedRoutes,
  } from './recommendation'
  
  import type {
    EvaluatedRoute,
  } from '../types/api.types'
  
  function makeRoute(
    id: string,
    rank: number | null,
  ): EvaluatedRoute {
  
    // Minimal fixture for testing ranking utilities.
  
    return {
      id,
  
      recommendation: {
        rank,
  
        eligible: rank !== null,
      },
    } as EvaluatedRoute
  }
  
  describe('recommendation utilities', () => {
  
    it('formats duration in hours and minutes', () => {
  
      expect(
        formatDuration(18600),
      ).toBe('5h 10m')
    })
  
    it('formats duration below one hour', () => {
  
      expect(
        formatDuration(1800),
      ).toBe('30m')
    })
  
    it('formats positive duration difference', () => {
  
      expect(
        formatDurationDifference(3000),
      ).toBe('+50m')
    })
  
    it('formats negative duration difference', () => {
  
      expect(
        formatDurationDifference(-1800),
      ).toBe('-30m')
    })
  
    it('formats zero duration difference', () => {
  
      expect(
        formatDurationDifference(0),
      ).toBe('No additional time')
    })
  
    it('formats average risk', () => {
  
      expect(
        formatRiskScore(1.456),
      ).toBe('1.46')
    })
  
    it('handles unavailable risk score', () => {
  
      expect(
        formatRiskScore(null),
      ).toBe('Unavailable')
    })
  
    it('sorts routes using backend ranks', () => {
  
      const routes = [
        makeRoute('route_1', 2),
  
        makeRoute('route_2', 1),
  
        makeRoute('route_3', null),
      ]
  
      const result = getRankedRoutes(routes)
  
      expect(
        result.map(route => route.id),
      ).toEqual([
        'route_2',
        'route_1',
        'route_3',
      ])
    })
  
    it('does not modify original route order', () => {
  
      const routes = [
        makeRoute('route_1', 2),
  
        makeRoute('route_2', 1),
      ]
  
      getRankedRoutes(routes)
  
      expect(routes[0].id).toBe('route_1')
    })
  
    it('filters eligible routes', () => {
  
      const routes = [
        makeRoute('route_1', 1),
  
        makeRoute('route_2', null),
      ]
  
      expect(
        getEligibleRoutes(routes),
      ).toHaveLength(1)
    })
  
    it('filters excluded routes', () => {
  
      const routes = [
        makeRoute('route_1', 1),
  
        makeRoute('route_2', null),
      ]
  
      expect(
        getExcludedRoutes(routes)[0].id,
      ).toBe('route_2')
    })
  })