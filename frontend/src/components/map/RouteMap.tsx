
import {
    useEffect,
    useMemo,
  } from 'react'
  
  import {
    MapContainer,
    TileLayer,
    Polyline,
    CircleMarker,
    Popup,
    Tooltip,
    useMap,
  } from 'react-leaflet'
  
  import type {
    LatLngTuple,
  } from 'leaflet'
  
  import type {
    EvaluatedRoute,
    WeatherCorridorResponse,
  } from '../../types/api.types'
  
  import {
    RISK_COLORS,
    RISK_LABELS,
  } from '../../constants/risk'
  
  import {
    buildRiskPolylines,
    toLeafletPositions,
    getRouteColor,
  } from '../../utils/map'
  
  import CheckpointPopup from './CheckpointPopup'
  
  import WeatherHeatmap from './WeatherHeatmap'
  
  interface RouteMapProps {
    routes: EvaluatedRoute[]
  
    selectedRouteId: string | null
  
    onRouteSelect: (routeId: string) => void
  
    corridor?: WeatherCorridorResponse
  
    selectedHour: number
  
    showHeatmap: boolean
  
    showAllCheckpoints: boolean
  
    showRiskSegments: boolean

    timezoneName: string
  }
  
  const DEFAULT_CENTER: LatLngTuple = [
    39.8283,
    -98.5795,
  ]
  
  function FitRoutes({
    routes,
  }: {
    routes: EvaluatedRoute[]
  }) {
    const map = useMap()
  
    useEffect(() => {
      const points = routes.flatMap(route =>
        toLeafletPositions(
          route.geometry.coordinates,
        ),
      )
  
      if (points.length > 0) {
        map.fitBounds(points, {
          padding: [35, 35],
          maxZoom: 12,
        })
      }
    }, [map, routes])
  
    return null
  }
  
  export default function RouteMap({
    routes,
    selectedRouteId,
    onRouteSelect,
    corridor,
    selectedHour,
    showHeatmap,
    showAllCheckpoints,
    showRiskSegments,
    timezoneName,
  }: RouteMapProps) {
  
    const routeLayers = useMemo(
      () => routes.map((route, index) => ({
        route,
  
        color: getRouteColor(index),
  
        positions: toLeafletPositions(
          route.geometry.coordinates,
        ),
  
        riskPolylines: buildRiskPolylines(route),
      })),
  
      [routes],
    )
  
    const orderedLayers = [...routeLayers].sort(
      (first, second) =>
        Number(first.route.id === selectedRouteId) -
        Number(second.route.id === selectedRouteId),
    )
  
    return (
      <>
      <div className="relative isolate h-[450px] overflow-hidden rounded-xl border border-slate-200 lg:h-[620px]">
  
        <MapContainer
          center={DEFAULT_CENTER}
          zoom={4}
          scrollWheelZoom
          className="h-full w-full"
        >
  
          <TileLayer
            attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
            url="https://tile.openstreetmap.org/{z}/{x}/{y}.png"
          />
  
          <FitRoutes routes={routes} />
  
          {corridor && (
            <WeatherHeatmap
              data={corridor}
              selectedHour={selectedHour}
              visible={showHeatmap}
            />
          )}
  
          {orderedLayers.map(layer => {
            const { route, positions, color } = layer
  
            const selected =
              route.id === selectedRouteId
  
            return (
              <Polyline
                key={`base-${route.id}`}
                positions={positions}
  
                pathOptions={{
                  color,
  
                  weight: selected ? 9 : 6,
  
                  opacity: selected ? 0.95 : 0.55,
  
                  dashArray:
                    route.recommendation.eligible
                      ? undefined
                      : '8 6',
                }}
  
                eventHandlers={{
                  click: () => onRouteSelect(route.id),
                }}
              >
                <Tooltip>
                  {route.name}
                  {' · '}
                  {route.distance_miles.toFixed(1)} mi
                </Tooltip>
              </Polyline>
            )
          })}
  
          {showRiskSegments &&
            orderedLayers.flatMap(layer =>
              layer.riskPolylines.map(
                ({ segment, positions }) => (
                  <Polyline
                    key={`${layer.route.id}-${segment.id}`}
                    positions={positions}
  
                    pathOptions={{
                      color:
                        RISK_COLORS[segment.risk_level],
  
                      weight:
                        layer.route.id === selectedRouteId
                          ? 5
                          : 3,
  
                      opacity:
                        layer.route.id === selectedRouteId
                          ? 1
                          : 0.65,
                    }}
  
                    eventHandlers={{
                      click: () =>
                        onRouteSelect(layer.route.id),
                    }}
                  >
                    <Tooltip>
                      {layer.route.name}
                      {' · '}
                      {RISK_LABELS[segment.risk_level]}
                      {' · '}
                      {segment.distance_miles.toFixed(1)} mi
                    </Tooltip>
                  </Polyline>
                ),
              ),
            )}
  
          {orderedLayers.flatMap(({ route }) => {
            if (
              !showAllCheckpoints &&
              route.id !== selectedRouteId
            ) {
              return []
            }
  
            return route.checkpoints.map(checkpoint => (
              <CircleMarker
                key={`${route.id}-${checkpoint.id}`}
  
                center={[
                  checkpoint.latitude,
                  checkpoint.longitude,
                ]}
  
                radius={
                  checkpoint.type === 'intermediate'
                    ? 5
                    : 8
                }
  
                pathOptions={{
                  color: '#ffffff',
  
                  weight: 2,
  
                  fillColor:
                    RISK_COLORS[checkpoint.risk.level],
  
                  fillOpacity: 1,
                }}
              >
                <Tooltip>
                  {route.name}
                  {' · '}
                  CP {checkpoint.index}
                </Tooltip>
  
                <Popup maxWidth={320}>
                <CheckpointPopup
  checkpoint={checkpoint}
  routeName={route.name}
  timezoneName={timezoneName}
/>
                </Popup>
              </CircleMarker>
            ))
          })}
  
        </MapContainer>
  
        {routes.length === 0 && (
          <div className="pointer-events-none absolute inset-x-0 bottom-8 z-[500] flex justify-center px-4">
            <div className="rounded-lg bg-white/95 px-4 py-3 text-center text-sm shadow-lg">
              Enter your journey details to display routes.
            </div>
          </div>
        )}
  
        {routes.length > 0 && (
          <div className="absolute left-3 top-20 z-[500] space-y-2 rounded-lg bg-white/95 p-3 shadow">
            {routeLayers.map(({ route, color }) => (
              <button
                key={route.id}
                type="button"
                onClick={() => onRouteSelect(route.id)}
                className="flex items-center gap-2 text-xs"
              >
                <span
                  className="h-1 w-5 rounded-full"
                  style={{
                    backgroundColor: color,
                  }}
                />
  
                <span className={
                  route.id === selectedRouteId
                    ? 'font-bold'
                    : 'text-slate-600'
                }>
                  {route.name}
                </span>
              </button>
            ))}
          </div>
        )}
  
      </div>
      {routes.length > 0 && (
        <details className="mt-3 rounded-lg border border-slate-200 p-3 text-sm">
          <summary className="cursor-pointer font-medium">Checkpoint details</summary>
          {routes.filter(route => showAllCheckpoints || route.id === selectedRouteId).map(route => (
            <section key={route.id} className="mt-3">
              <h3 className="font-medium">{route.name}</h3>
              {route.checkpoints.map(checkpoint => (
                <details key={checkpoint.id} className="ml-3 mt-2">
                  <summary className="cursor-pointer">
                    Checkpoint {checkpoint.index} &middot; {checkpoint.distance_miles.toFixed(1)} mi &middot;{' '}
                    {RISK_LABELS[checkpoint.risk.level]}
                  </summary>
                  <div className="p-2">
                    <CheckpointPopup
                      checkpoint={checkpoint}
                      routeName={route.name}
                      timezoneName={timezoneName}
                    />
                  </div>
                </details>
              ))}
            </section>
          ))}
        </details>
      )}
      </>
    )
  }
  