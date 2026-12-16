
import {
    describe,
    expect,
    it,
  } from 'vitest'
  
  import type {
    HeatmapPoint,
    HeatmapFrame,
  } from '../types/api.types'
  
  import {
    toHeatmapCoordinates,
    getUnknownPoints,
    getForecastFrame,
    RISK_INTENSITIES,
  } from '../utils/heatmap'
  
  
  const points: HeatmapPoint[] = [
    {
      id: 'point_0',
  
      latitude: 41.8781,
  
      longitude: -87.6298,
    },
  
    {
      id: 'point_1',
  
      latitude: 42.3314,
  
      longitude: -83.0458,
    },
  
    {
      id: 'point_2',
  
      latitude: 42.1,
  
      longitude: -85.1,
    },
  ]
  
  
  const frame: HeatmapFrame = {
    hour: 0,
  
    forecast_time: '2026-01-01T08:00:00Z',
  
    risk_scores: [0, 4, null],
  
    available_points: 2,
  
    missing_points: 1,
  
    complete: false,
  }
  
  
  describe('Heatmap utilities', () => {
  
    it('converts risk scores to heatmap intensities', () => {
  
      const result = toHeatmapCoordinates(
        points,
        frame,
      )
  
      expect(result).toEqual([
        [
          41.8781,
          -87.6298,
          0.05,
        ],
  
        [
          42.3314,
          -83.0458,
          1,
        ],
      ])
    })
  
    it('excludes unknown weather from heat layer', () => {
  
      const result = toHeatmapCoordinates(
        points,
        frame,
      )
  
      expect(result).toHaveLength(2)
    })
  
    it('returns unknown weather locations', () => {
  
      const result = getUnknownPoints(
        points,
        frame,
      )
  
      expect(result).toEqual([
        points[2],
      ])
    })
  
    it('finds the selected forecast frame', () => {
  
      const secondFrame: HeatmapFrame = {
        ...frame,
  
        hour: 1,
      }
  
      expect(
        getForecastFrame(
          [frame, secondFrame],
          1,
        ),
      ).toEqual(secondFrame)
    })
  
    it('returns undefined for missing forecast hours', () => {
  
      expect(
        getForecastFrame(
          [frame],
          48,
        ),
      ).toBeUndefined()
    })
  
    it('returns no heatmap coordinates when weather is missing', () => {
  
      const missingFrame: HeatmapFrame = {
        ...frame,
  
        risk_scores: [
          null,
          null,
          null,
        ],
      }
  
      expect(
        toHeatmapCoordinates(
          points,
          missingFrame,
        ),
      ).toEqual([])
    })
  
    it('increases intensity with risk score', () => {
  
      expect(RISK_INTENSITIES[0])
        .toBeLessThan(RISK_INTENSITIES[1])
  
      expect(RISK_INTENSITIES[1])
        .toBeLessThan(RISK_INTENSITIES[2])
  
      expect(RISK_INTENSITIES[2])
        .toBeLessThan(RISK_INTENSITIES[3])
  
      expect(RISK_INTENSITIES[3])
        .toBeLessThan(RISK_INTENSITIES[4])
    })
  
  })
  