
import apiClient from './client'

import type {
  HealthResponse,
  GeocodeResponse,
  RouteGenerateRequest,
  RouteGenerateResponse,
  CheckpointRequest,
  CheckpointResponse,
  RouteWeatherRequest,
  RouteWeatherResponse,
  RouteRiskRequest,
  RouteRiskResponse,
} from '../types/api.types'

export const routesApi = {
  getHealth: async (): Promise<HealthResponse> => {
    const response =
      await apiClient.get<HealthResponse>(
        '/health/',
      )

    return response.data
  },

  searchLocations: async (
    query: string,
    limit = 5,
    signal?: AbortSignal,
  ): Promise<GeocodeResponse> => {
    const response =
      await apiClient.get<GeocodeResponse>(
        '/geocode/',
        {
          params: { query, limit },
          signal,
        },
      )

    return response.data
  },

  generateRoutes: async (
    payload: RouteGenerateRequest,
  ): Promise<RouteGenerateResponse> => {
    const response =
      await apiClient.post<RouteGenerateResponse>(
        '/routes/generate/',
        payload,
      )

    return response.data
  },

  generateCheckpoints: async (
    payload: CheckpointRequest,
  ): Promise<CheckpointResponse> => {
    const response =
      await apiClient.post<CheckpointResponse>(
        '/routes/checkpoints/',
        payload,
      )

    return response.data
  },

  generateRouteWeather: async (
    payload: RouteWeatherRequest,
  ): Promise<RouteWeatherResponse> => {
    const response =
      await apiClient.post<RouteWeatherResponse>(
        '/routes/weather/',
        payload,
      )

    return response.data
  },

  generateRouteRisk: async (
    payload: RouteRiskRequest,
  ): Promise<RouteRiskResponse> => {
    const response =
      await apiClient.post<RouteRiskResponse>(
        '/routes/risk/',
        payload,
      )

    return response.data
  },
}
