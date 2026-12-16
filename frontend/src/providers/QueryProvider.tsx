
import {
    QueryClient,
    QueryClientProvider,
  } from '@tanstack/react-query'
  
  import type { ReactNode } from 'react'
  
  const queryClient = new QueryClient({
    defaultOptions: {
      queries: {
        staleTime: 5 * 60 * 1000,
        gcTime: 10 * 60 * 1000,
        retry: false,
        refetchOnWindowFocus: false,
      },
      mutations: {
        retry: false,
      },
    },
  })
  
  interface QueryProviderProps {
    children: ReactNode
  }
  
  export default function QueryProvider({
    children,
  }: QueryProviderProps) {
    return (
      <QueryClientProvider client={queryClient}>
        {children}
      </QueryClientProvider>
    )
  }
  