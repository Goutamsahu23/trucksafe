
import { useMutation } from '@tanstack/react-query'

import { routesApi } from '../api/routes.api'

import type {
  WeatherCorridorRequest,
} from '../types/api.types'


export function useWeatherCorridor() {

  return useMutation({

    mutationKey: [
      'weather-corridor',
    ],

    mutationFn: (
      payload: WeatherCorridorRequest,
    ) => routesApi.getWeatherCorridor(
      payload,
    ),

    retry: false,
  })
}
