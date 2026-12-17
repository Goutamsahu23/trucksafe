import { expect, it } from 'vitest'
import type { EvaluatedRoute } from '../types/api.types'
import { buildRiskPolylines } from './map'

it('keeps the road vertices and endpoint when drawing the final risk segment', () => {
  const route = {
    geometry: { coordinates: [[-121, 38], [-120.5, 38.1], [-120, 38.2]] },
    distance_meters: 1000,
    checkpoints: [
      { id: 'start', distance_meters: 400, latitude: 38.08, longitude: -120.6 },
      { id: 'end', distance_meters: 1000, latitude: 38.2, longitude: -120 },
    ],
    risk_segments: [{ start_checkpoint_id: 'start', end_checkpoint_id: 'end' }],
  } as EvaluatedRoute

  expect(buildRiskPolylines(route)[0].positions).toEqual([
    [38.08, -120.6], [38.1, -120.5], [38.2, -120],
  ])
})
