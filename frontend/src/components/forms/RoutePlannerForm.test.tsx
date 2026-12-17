import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { expect, it, vi } from 'vitest'
import RoutePlannerForm from './RoutePlannerForm'

vi.mock('../../hooks/useLocationSearch', () => ({
  useLocationSearch: (query: string) => ({
    locations: query === 'Sacramento'
      ? [
          { id: 'uy', label: 'Colonia, Uruguay', latitude: -34, longitude: -57 },
          { id: 'ca', label: 'Sacramento, CA, USA', latitude: 38.58, longitude: -121.47 },
        ]
      : [{ id: 'st', label: 'Stockton, CA, USA', latitude: 37.95, longitude: -121.28 }],
    isSearching: false,
    isError: false,
    isReady: true,
  }),
}))

it('requires an active keyboard suggestion and submits the intended route', async () => {
  const analyze = vi.fn()
  render(<RoutePlannerForm onAnalyze={analyze} isPending={false} />)

  const origin = screen.getByRole('combobox', { name: 'Origin' })
  fireEvent.focus(origin)
  fireEvent.change(origin, { target: { value: 'Sacramento' } })
  fireEvent.keyDown(origin, { key: 'Enter' })
  expect(origin).toHaveValue('Sacramento')
  fireEvent.keyDown(origin, { key: 'ArrowDown' })
  fireEvent.keyDown(origin, { key: 'ArrowDown' })
  expect(screen.getByRole('option', { name: 'Sacramento, CA, USA', selected: true })).toHaveTextContent('Sacramento, CA, USA')
  fireEvent.keyDown(origin, { key: 'Enter' })

  const destination = screen.getByRole('combobox', { name: 'Destination' })
  fireEvent.focus(destination)
  fireEvent.change(destination, { target: { value: 'Stockton' } })
  fireEvent.click(screen.getByRole('option', { name: 'Stockton, CA, USA' }))
  fireEvent.click(screen.getByRole('button', { name: 'Analyze routes' }))

  await waitFor(() => expect(analyze).toHaveBeenCalledWith(
    expect.objectContaining({
      origin: expect.objectContaining({ label: 'Sacramento, CA, USA' }),
      destination: expect.objectContaining({ label: 'Stockton, CA, USA' }),
      load_weight_lbs: 20000,
    }),
    expect.any(String),
  ))
})
