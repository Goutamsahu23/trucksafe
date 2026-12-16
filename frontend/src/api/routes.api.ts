
import apiClient from './client'
import type { HealthResponse } from '../types/api.types'

export const routesApi = {
  getHealth: async (): Promise<HealthResponse> => {
    const response = await apiClient.get<HealthResponse>(
      '/health/'
    )

    return response.data
  },
}
