
import { isAxiosError } from 'axios'

function extractMessages(
  value: unknown,
): string[] {
  if (typeof value === 'string') {
    return [value]
  }

  if (Array.isArray(value)) {
    return value.flatMap(extractMessages)
  }

  if (value && typeof value === 'object') {
    return Object.entries(value)
      .flatMap(([key, item]) =>
        extractMessages(item).map(message =>
          key === 'detail'
            ? message
            : `${key}: ${message}`,
        ),
      )
  }

  return []
}

export function getApiErrorMessage(
  error: unknown,
): string {
  if (isAxiosError(error)) {
    const status = error.response?.status

    if (status === 429) {
      return 'Too many requests. Please try again later.'
    }

    if (
      error.code === 'ECONNABORTED' ||
      error.code === 'ETIMEDOUT'
    ) {
      return 'The request timed out. Try a shorter route or a larger checkpoint interval.'
    }

    if (!error.response) {
      return 'Unable to connect to the backend. Check your connection and API configuration.'
    }

    const messages = extractMessages(
      error.response.data,
    )

    if (
      typeof error.response.data !== 'string' &&
      messages.length > 0
    ) {
      return messages.join(' ')
    }

    if (status === 404) {
      return 'No matching route or API resource was found.'
    }

    if (status && status >= 500) {
      return 'The backend or an external weather or routing service is unavailable.'
    }

    return `Request failed (${status ?? 'unknown'}).`
  }

  if (error instanceof Error) {
    return error.message
  }

  return 'An unexpected error occurred.'
}
