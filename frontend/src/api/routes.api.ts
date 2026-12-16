
import apiClient from './client'

import type {
  HealthResponse,
  GeocodeResponse,
} from '../types/api.types'

export const routesApi = {
  getHealth: async (): Promise<HealthResponse> => {
    const response =
      await apiClient.get<HealthResponse>('/health/')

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
          params: {
            query,
            limit,
          },
          signal,
        },
      )

    return response.data
  },
}
