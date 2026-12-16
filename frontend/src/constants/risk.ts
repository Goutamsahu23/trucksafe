
import type {
    RiskLevel,
  } from '../types/api.types'
  
  export const RISK_COLORS: Record<
    RiskLevel,
    string
  > = {
    low: '#22c55e',
  
    moderate: '#eab308',
  
    high: '#f97316',
  
    severe: '#ef4444',
  
    no_travel: '#7f1d1d',
  
    unknown: '#94a3b8',
  }
  
  export const RISK_LABELS: Record<
    RiskLevel,
    string
  > = {
    low: 'Low',
  
    moderate: 'Moderate',
  
    high: 'High',
  
    severe: 'Severe',
  
    no_travel: 'No Travel',
  
    unknown: 'Unknown',
  }
  
  export const RISK_DESCRIPTIONS: Record<
    RiskLevel,
    string
  > = {
    low: 'Low risk under the evaluated weather rules.',
  
    moderate: 'Elevated weather risk. Use caution.',
  
    high: 'Hazardous forecasted weather conditions.',
  
    severe: 'Severe forecasted weather risk.',
  
    no_travel: 'Route violates a no-travel rule.',
  
    unknown: 'Insufficient weather data to assess risk.',
  }
  
  export const RISK_ORDER: RiskLevel[] = [
    'low',
  
    'moderate',
  
    'high',
  
    'severe',
  
    'no_travel',
  
    'unknown',
  ]
  
  export function getRiskColor(
    level: RiskLevel,
  ): string {
    return RISK_COLORS[level]
  }
  
  export function getRiskLabel(
    level: RiskLevel,
  ): string {
    return RISK_LABELS[level]
  }
  
  export function getRiskDescription(
    level: RiskLevel,
  ): string {
    return RISK_DESCRIPTIONS[level]
  }
  