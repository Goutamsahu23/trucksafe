
import { useState } from 'react'

import {
  MapPin,
  LoaderCircle,
  X,
} from 'lucide-react'

import { useLocationSearch } from '../../hooks/useLocationSearch'

import type {
  RouteLocation,
} from '../../types/api.types'

interface LocationAutocompleteProps {
  id: string
  label: string
  placeholder: string
  value: RouteLocation | null
  onChange: (value: RouteLocation | null) => void
  error?: string
}

export default function LocationAutocomplete({
  id,
  label,
  placeholder,
  value,
  onChange,
  error,
}: LocationAutocompleteProps) {
  const [query, setQuery] = useState('')
  const [focused, setFocused] = useState(false)

  const {
    locations,
    isSearching,
    isError,
    isReady,
  } = useLocationSearch(
    query,
    focused && !value,
  )

  const showResults =
    focused &&
    !value &&
    query.trim().length >= 3

  return (
    <div className="relative">
      <label
        htmlFor={id}
        className="field-label"
      >
        {label}
      </label>

      <div className="relative">
        <MapPin
          size={16}
          className="absolute left-3 top-3 text-slate-400"
        />

        <input
          id={id}
          type="text"
          autoComplete="off"
          placeholder={placeholder}
          value={value?.label ?? query}
          aria-invalid={Boolean(error)}

          onFocus={() => setFocused(true)}

          onBlur={() => setFocused(false)}

          onChange={event => {
            setQuery(event.target.value)

            if (value) {
              onChange(null)
            }
          }}

          onKeyDown={event => {
            if (event.key === 'Enter' && !value) {
              event.preventDefault()

              if (locations.length > 0) {
                const location = locations[0]

                setQuery(location.label)

                onChange({
                  label: location.label,
                  latitude: location.latitude,
                  longitude: location.longitude,
                })

                setFocused(false)
              }
            }

            if (event.key === 'Escape') {
              setFocused(false)
            }
          }}

          className="field-input pl-9 pr-9"
        />

        {isSearching ? (
          <LoaderCircle
            size={17}
            className="absolute right-3 top-3 animate-spin text-blue-600"
          />
        ) : value ? (
          <button
            type="button"
            aria-label={`Clear ${label}`}
            onClick={() => {
              setQuery('')
              onChange(null)
            }}
            className="absolute right-3 top-3 text-slate-400"
          >
            <X size={16} />
          </button>
        ) : null}
      </div>

      {showResults && (
        <div
          className="absolute z-50 mt-1 max-h-64 w-full overflow-y-auto rounded-lg border border-slate-200 bg-white shadow-lg"
          onMouseDown={event => event.preventDefault()}
        >
          {isSearching && (
            <p className="p-3 text-sm text-slate-500">
              Searching locations...
            </p>
          )}

          {isError && (
            <p className="p-3 text-sm text-red-600">
              Location search failed. Try again.
            </p>
          )}

          {!isSearching &&
            !isError &&
            isReady &&
            locations.length === 0 && (
              <p className="p-3 text-sm text-slate-500">
                No matching locations found.
              </p>
            )}

          {!isSearching &&
            locations.map((location, index) => (
              <button
                key={location.id ?? `${location.label}-${index}`}
                type="button"
                className="flex w-full items-start gap-2 border-b border-slate-100 p-3 text-left text-sm hover:bg-blue-50"
                onClick={() => {
                  setQuery(location.label)

                  onChange({
                    label: location.label,
                    latitude: location.latitude,
                    longitude: location.longitude,
                  })

                  setFocused(false)
                }}
              >
                <MapPin
                  size={15}
                  className="mt-0.5 shrink-0 text-slate-400"
                />

                <span>{location.label}</span>
              </button>
            ))}
        </div>
      )}

      {error && (
        <p className="field-error">
          {error}
        </p>
      )}
    </div>
  )
}
