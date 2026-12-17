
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
  const [activeIndex, setActiveIndex] = useState(-1)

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

  const listId = id + '-suggestions'
  const listOpen = showResults && !isSearching && !isError && locations.length > 0
  const activeLocation = listOpen ? locations[activeIndex] : undefined

  function selectLocation(location: RouteLocation) {
    setQuery(location.label ?? '')
    setActiveIndex(-1)
    setFocused(false)
    onChange(location)
  }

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
          role="combobox"
          aria-autocomplete="list"
          aria-expanded={listOpen}
          aria-controls={listOpen ? listId : undefined}
          aria-activedescendant={activeLocation ? listId + '-' + activeIndex : undefined}
          aria-invalid={Boolean(error)}
          aria-describedby={error ? id + '-error' : undefined}

          onFocus={() => setFocused(true)}

          onBlur={() => {
            setFocused(false)
            setActiveIndex(-1)
          }}

          onChange={event => {
            setQuery(event.target.value)
            setFocused(true)
            setActiveIndex(-1)

            if (value) {
              onChange(null)
            }
          }}

          onKeyDown={event => {
            if (event.key === 'Escape' && showResults) {
              event.preventDefault()
              setFocused(false)
              setActiveIndex(-1)
            }

            if ((event.key === 'ArrowDown' || event.key === 'ArrowUp') && !value) {
              event.preventDefault()
              setFocused(true)
              if (listOpen) {
                const nextIndex = event.key === 'ArrowDown'
                  ? Math.min(activeIndex + 1, locations.length - 1)
                  : activeIndex < 0 ? locations.length - 1 : Math.max(activeIndex - 1, 0)
                setActiveIndex(nextIndex)
                document.getElementById(listId + '-' + nextIndex)?.scrollIntoView?.({ block: 'nearest' })
              }
            }

            if (event.key === 'Enter' && showResults) {
              event.preventDefault()
              if (activeLocation) selectLocation(activeLocation)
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
          <p role="status" className={listOpen ? 'sr-only' : 'p-3 text-sm text-slate-600'}>
            {isSearching ? 'Searching locations...' :
              isError ? 'Location search failed. Try again.' :
              listOpen ? locations.length + ' locations found.' :
              isReady ? 'No matching locations found.' : ''}
          </p>

          {listOpen && (
            <ul id={listId} role="listbox" aria-label={label + ' suggestions'}>
              {locations.map((location, index) => (
                <li
                  key={location.id ?? index}
                  id={listId + '-' + index}
                  role="option"
                  aria-selected={index === activeIndex}
                  className={'flex w-full cursor-pointer items-start gap-2 border-b border-slate-100 p-3 text-sm hover:bg-blue-50 ' +
                    (index === activeIndex ? 'bg-blue-100' : '')}
                  onClick={() => selectLocation(location)}
                >
                  <MapPin aria-hidden="true" size={15} className="mt-0.5 shrink-0 text-slate-400" />
                  <span>{location.label}</span>
                </li>
              ))}
            </ul>
          )}
        </div>
      )}

      {error && (
        <p id={id + '-error'} className="field-error">
          {error}
        </p>
      )}
    </div>
  )
}
