
import { useMutation } from '@tanstack/react-query'

import { routesApi } from '../api/routes.api'

import type {
  RouteAnalysisRequest,
} from '../types/api.types'


export function useRouteAnalysis() {

  return useMutation({
    mutationKey: [
      'route-analysis',
    ],

    mutationFn: (
      payload: RouteAnalysisRequest,
    ) => routesApi.analyzeRoutes(
      payload,
    ),

    retry: false,
  })
}
