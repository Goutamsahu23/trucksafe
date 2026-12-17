
import {
    useEffect,
    useState,
  } from 'react'
  
  import { useQuery } from '@tanstack/react-query'
  
  import { routesApi } from '../api/routes.api'
  
  export function useLocationSearch(
    query: string,
    enabled = true,
  ) {
    const normalizedQuery = query.trim()
  
    const [debouncedQuery, setDebouncedQuery] =
      useState(normalizedQuery)
  
    useEffect(() => {
      const timer = setTimeout(() => {
        setDebouncedQuery(normalizedQuery)
      }, 400)
  
      return () => clearTimeout(timer)
    }, [normalizedQuery])
  
    const ready =
      enabled &&
      debouncedQuery.length >= 3 &&
      debouncedQuery === normalizedQuery
  
    const result = useQuery({
      queryKey: [
        'location-search',
        debouncedQuery,
      ],
  
      queryFn: ({ signal }) =>
        routesApi.searchLocations(
          debouncedQuery,
          5,
          signal,
        ),
  
      enabled: ready,
  
      staleTime: 5 * 60 * 1000,
  
      retry: false,
    })
  
    return {
      locations: ready
        ? result.data?.results ?? []
        : [],
  
      isSearching:
        enabled &&
        normalizedQuery.length >= 3 &&
        (!ready || result.isFetching),
  
      isError: ready && result.isError,
  
      isReady: ready,
    }
  }
  