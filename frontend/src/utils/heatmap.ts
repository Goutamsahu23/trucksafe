
import type {
    HeatmapPoint,
    HeatmapFrame,
    RiskScore,
    RiskLevel,
  } from '../types/api.types'
  
  export type HeatmapCoordinate = [
    number,
    number,
    number,
  ]
  
  export const RISK_INTENSITIES: Record<
    RiskScore,
    number
  > = {
    0: 0.05,
  
    1: 0.25,
  
    2: 0.50,
  
    3: 0.75,
  
    4: 1,
  }
  
  export const SCORE_TO_RISK: Record<
    RiskScore,
    RiskLevel
  > = {
    0: 'low',
  
    1: 'moderate',
  
    2: 'high',
  
    3: 'severe',
  
    4: 'no_travel',
  }
  
  export function toHeatmapCoordinates(
    points: HeatmapPoint[],
    frame: HeatmapFrame,
  ): HeatmapCoordinate[] {
    const result: HeatmapCoordinate[] = []
  
    points.forEach((point, index) => {
      const score = frame.risk_scores[index]
  
      if (
        score === null ||
        score === undefined ||
        !(score in RISK_INTENSITIES)
      ) {
        return
      }
  
      result.push([
        point.latitude,
  
        point.longitude,
  
        RISK_INTENSITIES[score],
      ])
    })
  
    return result
  }
  
  export function getUnknownPoints(
    points: HeatmapPoint[],
    frame: HeatmapFrame,
  ): HeatmapPoint[] {
    return points.filter((_, index) => {
      const score = frame.risk_scores[index]
  
      return (
        score === null ||
        score === undefined
      )
    })
  }
  
  export function getForecastFrame(
    frames: HeatmapFrame[],
    hour: number,
  ): HeatmapFrame | undefined {
    return frames.find(
      frame => frame.hour === hour,
    )
  }
  