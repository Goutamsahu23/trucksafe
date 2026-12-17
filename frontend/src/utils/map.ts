
import type { LatLngTuple } from 'leaflet'

import type {
  GeoJSONCoordinate,
  EvaluatedRoute,
  RiskSegment,
} from '../types/api.types'

const EARTH_RADIUS_METERS = 6371008.8

export const ROUTE_COLORS = [
  '#2563eb',
  '#7c3aed',
  '#0891b2',
]

export function toLatLng(
  coordinate: GeoJSONCoordinate,
): LatLngTuple {
  return [
    coordinate[1],
    coordinate[0],
  ]
}

export function toLeafletPositions(
  coordinates: GeoJSONCoordinate[],
): LatLngTuple[] {
  return coordinates.map(toLatLng)
}

export function getRouteColor(
  index: number,
): string {
  return ROUTE_COLORS[
    index % ROUTE_COLORS.length
  ]
}

function radians(value: number): number {
  return value * Math.PI / 180
}

export function geographicDistance(
  first: GeoJSONCoordinate,
  second: GeoJSONCoordinate,
): number {
  const lat1 = radians(first[1])
  const lat2 = radians(second[1])

  const latitudeDifference =
    lat2 - lat1

  const longitudeDifference =
    radians(second[0] - first[0])

  const a =
    Math.sin(latitudeDifference / 2) ** 2 +
    Math.cos(lat1) *
    Math.cos(lat2) *
    Math.sin(longitudeDifference / 2) ** 2

  return (
    2 *
    EARTH_RADIUS_METERS *
    Math.asin(
      Math.sqrt(Math.min(1, Math.max(0, a))),
    )
  )
}

export function cumulativeDistances(
  coordinates: GeoJSONCoordinate[],
): number[] {
  if (coordinates.length === 0) {
    return []
  }

  const distances = [0]

  for (let index = 1; index < coordinates.length; index++) {
    distances.push(
      distances[index - 1] +
      geographicDistance(
        coordinates[index - 1],
        coordinates[index],
      ),
    )
  }

  return distances
}

export interface RiskPolyline {
  segment: RiskSegment
  positions: LatLngTuple[]
}

export function buildRiskPolylines(
  route: EvaluatedRoute,
): RiskPolyline[] {
  const coordinates =
    route.geometry.coordinates

  if (
    coordinates.length < 2 ||
    route.distance_meters <= 0
  ) {
    return []
  }

  const distances =
    cumulativeDistances(coordinates)

  const geometryLength =
    distances[distances.length - 1]

  if (geometryLength <= 0) {
    return []
  }

  const checkpointMap = new Map(
    route.checkpoints.map(checkpoint => [
      checkpoint.id,
      checkpoint,
    ]),
  )

  const result: RiskPolyline[] = []

  for (const segment of route.risk_segments) {
    const start = checkpointMap.get(
      segment.start_checkpoint_id,
    )

    const end = checkpointMap.get(
      segment.end_checkpoint_id,
    )

    if (!start || !end) {
      continue
    }

    const startDistance =
      start.distance_meters /
      route.distance_meters *
      geometryLength

    const endDistance =
      end.distance_meters /
      route.distance_meters *
      geometryLength

    const positions: LatLngTuple[] = [
      [
        start.latitude,
        start.longitude,
      ],
    ]

    // Preserve the original road vertices
    // located between adjacent checkpoints.

    for (let index = 0; index < coordinates.length; index++) {
      if (
        distances[index] > startDistance &&
        distances[index] < endDistance
      ) {
        positions.push(
          toLatLng(coordinates[index]),
        )
      }
    }

    positions.push([
      end.latitude,
      end.longitude,
    ])

    result.push({
      segment,
      positions,
    })
  }

  return result
}
