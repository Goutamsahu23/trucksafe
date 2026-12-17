import { CircleMarker, GeoJSON, Tooltip } from 'react-leaflet'
import type { RiskLevel, WeatherCorridorResponse } from '../../types/api.types'
import { getForecastFrame, getUnknownPoints, SCORE_TO_RISK } from '../../utils/heatmap'
import { RISK_COLORS, RISK_LABELS } from '../../constants/risk'

  interface WeatherHeatmapProps {
    data: WeatherCorridorResponse
  
    selectedHour: number
  
    visible?: boolean
  
    showSamplePoints?: boolean
  }
  
  
  export default function WeatherHeatmap({
    data,
  
    selectedHour,
  
    visible = true,
  
    showSamplePoints = true,
  }: WeatherHeatmapProps) {
  
    const frame = getForecastFrame(data.frames, selectedHour)

    if (!visible || !frame) {
      return null
    }
  
  
    const unknownPoints = getUnknownPoints(
      data.points,
      frame,
    )
  
  
    return (
      <>
  
        {data.cells.map((cell, index) => {
          const score = frame.risk_scores[index]
          const level = score == null ? 'unknown' : SCORE_TO_RISK[score]
          return (
            <GeoJSON
              key={index}
              data={cell}
              style={{
                fillColor: RISK_COLORS[level],
                fillOpacity: level === 'unknown' ? 0.35 : 0.28,
                stroke: false,
                interactive: false,
              }}
            />
          )
        })}

        {/* Known weather sample points */}
  
        {showSamplePoints &&
          data.points.map((point, index) => {
  
            const score = frame.risk_scores[index]
  
            if (
              score === null ||
              score === undefined
            ) {
              return null
            }
  
            const level: RiskLevel =
              SCORE_TO_RISK[score]
  
            return (
              <CircleMarker
                key={point.id}
  
                center={[
                  point.latitude,
                  point.longitude,
                ]}
  
                radius={4}
  
                pathOptions={{
                  color: RISK_COLORS[level],
  
                  fillColor:
                    RISK_COLORS[level],
  
                  fillOpacity: 0.9,
  
                  weight: 1,
                }}
              >
  
                <Tooltip>
  
                  <div className="space-y-1">
  
                    <strong>
                      {RISK_LABELS[level]}
                    </strong>
  
                    <div>
                      Risk score: {score}/4
                    </div>
  
                    <div>
                      Forecast: +{selectedHour}h
                    </div>
  
                    <div>
                      {point.latitude.toFixed(4)},
                      {' '}
                      {point.longitude.toFixed(4)}
                    </div>
  
                  </div>
  
                </Tooltip>
  
              </CircleMarker>
            )
          })
        }
  
  
        {/* Unavailable weather sample points */}
  
        {unknownPoints.map(point => (
  
          <CircleMarker
            key={point.id}
  
            center={[
              point.latitude,
              point.longitude,
            ]}
  
            radius={5}
  
            pathOptions={{
              color: RISK_COLORS.unknown,
  
              fillColor:
                RISK_COLORS.unknown,
  
              fillOpacity: 0.8,
  
              weight: 1,
            }}
          >
  
            <Tooltip>
  
              <div className="space-y-1">
  
                <strong>
                  Weather data unavailable
                </strong>
  
                <div>
                  Risk cannot be determined.
                </div>
  
                <div>
                  Forecast: +{selectedHour}h
                </div>
  
              </div>
  
            </Tooltip>
  
          </CircleMarker>
  
        ))}
  
      </>
    )
  }
  