
import { AlertCircle } from 'lucide-react'

import {
  getApiErrorMessage,
} from '../../utils/errors'

interface ErrorMessageProps {
  error: unknown
  title?: string
  onRetry?: () => void
}

export default function ErrorMessage({
  error,
  title = 'Unable to complete request',
  onRetry,
}: ErrorMessageProps) {
  return (
    <div
      role="alert"
      className="rounded-xl border border-red-200 bg-red-50 p-4"
    >
      <div className="flex items-start gap-3">
        <AlertCircle
          size={20}
          className="mt-0.5 shrink-0 text-red-600"
        />

        <div className="min-w-0 flex-1">
          <h3 className="font-semibold text-red-900">
            {title}
          </h3>

          <p className="mt-1 break-words text-sm text-red-700">
            {getApiErrorMessage(error)}
          </p>

          {onRetry && (
            <button
              type="button"
              onClick={onRetry}
              className="secondary-button mt-3"
            >
              Try again
            </button>
          )}
        </div>
      </div>
    </div>
  )
}
