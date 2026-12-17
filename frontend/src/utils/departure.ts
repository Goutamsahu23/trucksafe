
import dayjs from 'dayjs'

import utc from 'dayjs/plugin/utc'

import timezone from 'dayjs/plugin/timezone'

dayjs.extend(utc)
dayjs.extend(timezone)

const LOCAL_FORMAT = 'YYYY-MM-DDTHH:mm'


export function normalizeTimezone(
    timezoneName: string,
  ): string {
  
    const aliases: Record<string, string> = {
      'Asia/Calcutta': 'Asia/Kolkata',
      'US/Eastern': 'America/New_York',
      'US/Central': 'America/Chicago',
      'US/Mountain': 'America/Denver',
      'US/Pacific': 'America/Los_Angeles',
      'US/Alaska': 'America/Anchorage',
      'US/Hawaii': 'Pacific/Honolulu',
      'Etc/UTC': 'UTC',
      'Etc/GMT': 'UTC',
      'GMT': 'UTC',
    }
  
    if (aliases[timezoneName]) return aliases[timezoneName]

    try {
      const canonical = new Intl.DateTimeFormat('en', {
        timeZone: timezoneName,
      }).resolvedOptions().timeZone
      return aliases[canonical] ?? canonical
    } catch {
      return timezoneName
    }
  }
  
  
  export const BROWSER_TIMEZONE = normalizeTimezone(
    Intl.DateTimeFormat()
      .resolvedOptions()
      .timeZone || 'UTC',
  )
  
  
  export const DEPARTURE_TIMEZONES = [
    ...new Set(
      [
        BROWSER_TIMEZONE,
  
        'America/New_York',
        'America/Chicago',
        'America/Denver',
        'America/Phoenix',
        'America/Los_Angeles',
        'America/Anchorage',
        'Pacific/Honolulu',
  
        'America/Toronto',
        'America/Vancouver',
  
        'Asia/Kolkata',
        'Europe/London',
        'UTC',
      ].map(normalizeTimezone),
    ),
  ]
  

export function getDefaultDeparture(
  timezoneName = BROWSER_TIMEZONE,
): string {
  return dayjs()
    .add(1, 'hour')
    .tz(timezoneName)
    .format(LOCAL_FORMAT)
}

export function resolveDeparture(
  localDateTime: string,
  timezoneName: string,
): string {

  if (
    !/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}$/
      .test(localDateTime)
  ) {
    throw new Error(
      'Enter a valid departure date and time.',
    )
  }

  const naive = dayjs.utc(
    `${localDateTime}:00Z`,
  )

  if (
    !naive.isValid() ||
    naive.format(LOCAL_FORMAT) !== localDateTime
  ) {
    throw new Error('Invalid departure date.')
  }

  // Validate the selected IANA timezone.

  try {
    new Intl.DateTimeFormat('en-US', {
      timeZone: timezoneName,
    })
  } catch {
    throw new Error('Invalid departure timezone.')
  }

  // Obtain possible timezone offsets around
  // the requested local time.

  const offsets = new Set(
    [-36, 0, 36].map(hours =>
      naive
        .add(hours, 'hour')
        .tz(timezoneName)
        .utcOffset(),
    ),
  )

  const candidates = [...offsets]
    .map(offset =>
      naive.subtract(offset, 'minute'),
    )
    .filter(candidate =>
      candidate
        .tz(timezoneName)
        .format(LOCAL_FORMAT) === localDateTime,
    )

  if (candidates.length === 0) {
    throw new Error(
      'This local time does not exist because of a timezone transition.',
    )
  }

  if (candidates.length > 1) {
    throw new Error(
      'This local time is ambiguous because of daylight saving time. Choose another time.',
    )
  }

  return candidates[0].toISOString()
}
