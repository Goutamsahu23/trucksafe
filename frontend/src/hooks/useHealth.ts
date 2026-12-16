
import { useQuery } from '@tanstack/react-query'
import { routesApi } from '../api/routes.api'

export function useHealth() {
  return useQuery({
    queryKey: ['health'],
    queryFn: routesApi.getHealth,
    staleTime: 0,
  })
}
