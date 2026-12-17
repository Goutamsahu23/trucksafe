
import {
    useEffect,
    useMemo,
  } from 'react'
  
  import L from 'leaflet'
  
//   import 'leaflet.heat'
  
  import {
    CircleMarker,
    Tooltip,
    useMap,
  } from 'react-leaflet'
  
  import type {
    WeatherCorridorResponse,
    RiskLevel,
  } from '../../types/api.types'
  
  import {
    getForecastFrame,
    getUnknownPoints,
    toHeatmapCoordinates,
    SCORE_TO_RISK,
  } from '../../utils/heatmap'
  
  import {
    RISK_COLORS,
    RISK_LABELS,
  } from '../../constants/risk'
  
  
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
  
    const map = useMap()
  
    const frame = useMemo(
      () => getForecastFrame(
        data.frames,
        selectedHour,
      ),
  
      [data.frames, selectedHour],
    )
  
    const coordinates = useMemo(
      () => frame
        ? toHeatmapCoordinates(
            data.points,
            frame,
          )
        : [],
  
      [data.points, frame],
    )
  
  
    
useEffect(() => {

    if (!visible || coordinates.length === 0) {
      return
    }
  
    let cancelled = false
  
    let heatLayer:
      | ReturnType<typeof L.heatLayer>
      | undefined
  
    async function initializeHeatmap() {
  
      try {
  
        // Register the same Leaflet instance globally.
        Object.assign(window, {
          L,
        })
  
        // Load the plugin only after Leaflet
        // has been registered globally.
        if (typeof L.heatLayer !== 'function') {
  
          await import('leaflet.heat')
  
        }
  
        // Prevent outdated effects from adding layers.
        if (cancelled) {
          return
        }
  
        // Verify runtime plugin registration.
        if (typeof L.heatLayer !== 'function') {
  
          throw new Error(
            'Leaflet heatmap plugin was not registered.',
          )
  
        }
  
        heatLayer = L.heatLayer(
          coordinates,
          {
            radius: 32,
  
            blur: 25,
  
            max: 1,
  
            maxZoom: 8,
  
            minOpacity: 0.15,
  
            gradient: {
              0.05: '#22c55e',
  
              0.25: '#eab308',
  
              0.50: '#f97316',
  
              0.75: '#ef4444',
  
              1.00: '#7f1d1d',
            },
          },
        )
  
        heatLayer.addTo(map)
  
      } catch (error) {
  
        console.error(
          'Failed to initialize weather heatmap:',
          error,
        )
  
      }
    }
  
    void initializeHeatmap()
  
    return () => {
  
      cancelled = true
  
      if (heatLayer) {
  
        map.removeLayer(heatLayer)
  
      }
    }
  
  }, [
    map,
    coordinates,
    visible,
  ])
  
  
  
    if (!visible || !frame) {
      return null
    }
  
  
    const unknownPoints = getUnknownPoints(
      data.points,
      frame,
    )
  
  
    return (
      <>
  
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
  