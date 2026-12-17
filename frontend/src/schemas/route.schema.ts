
import { z } from 'zod'

import {
  resolveDeparture,
} from '../utils/departure'

const locationSchema = z.object({
  label: z.string().optional(),

  latitude: z.number()
    .min(-90)
    .max(90),

  longitude: z.number()
    .min(-180)
    .max(180),
})

export const routeFormSchema = z.object({

  origin: locationSchema.nullable(),

  destination: locationSchema.nullable(),

  departureLocal: z.string()
    .min(1, 'Select a departure date and time.'),

  timezone: z.string()
    .min(1, 'Select a departure timezone.'),

  loadWeight: z.number()
    .finite()
    .min(0, 'Load weight cannot be negative.'),

  checkpointInterval: z.union([
    z.literal(10),
    z.literal(25),
    z.literal(50),
  ]),

}).superRefine((data, context) => {

  if (!data.origin) {
    context.addIssue({
      code: 'custom',
      path: ['origin'],
      message: 'Select an origin from the search results.',
    })
  }

  if (!data.destination) {
    context.addIssue({
      code: 'custom',
      path: ['destination'],
      message: 'Select a destination from the search results.',
    })
  }

  if (
    data.origin &&
    data.destination &&
    data.origin.latitude === data.destination.latitude &&
    data.origin.longitude === data.destination.longitude
  ) {
    context.addIssue({
      code: 'custom',
      path: ['destination'],
      message: 'Origin and destination must be different.',
    })
  }

  try {
    const departure = new Date(
      resolveDeparture(
        data.departureLocal,
        data.timezone,
      ),
    ).getTime()

    const now = Date.now()

    if (departure < now - 5 * 60 * 1000) {
      context.addIssue({
        code: 'custom',
        path: ['departureLocal'],
        message: 'Departure cannot be in the past.',
      })
    }

    if (departure > now + 5 * 24 * 60 * 60 * 1000) {
      context.addIssue({
        code: 'custom',
        path: ['departureLocal'],
        message: 'Departure must be within the next five days.',
      })
    }

  } catch (error) {
    context.addIssue({
      code: 'custom',
      path: ['departureLocal'],
      message: error instanceof Error
        ? error.message
        : 'Invalid departure time.',
    })
  }
})

export type RouteFormValues =
  z.infer<typeof routeFormSchema>
