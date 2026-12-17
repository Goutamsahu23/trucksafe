
import dayjs from 'dayjs'

import utc from 'dayjs/plugin/utc'
import timezone from 'dayjs/plugin/timezone'

dayjs.extend(utc)
dayjs.extend(timezone)

export function toUTCISOString(
  localDateTime: string,
  timezoneName: string,
): string {
  return dayjs
    .tz(localDateTime, timezoneName)
    .utc()
    .toISOString()
}

export function formatDateTime(
  value: string,
  timezoneName: string,
): string {
  return dayjs
    .utc(value)
    .tz(timezoneName)
    .format('MMM D, YYYY - hh:mm A')
}

export function formatUTCDateTime(
  value: string,
): string {
  return dayjs
    .utc(value)
    .format('MMM D, YYYY - HH:mm [UTC]')
}



export function formatJourneyDateTime(
  value: string,
  timezoneName: string,
): string {

  const parsed = dayjs.utc(value)

  if (!parsed.isValid()) {
    return 'Unavailable'
  }

  try {

    const localTime = parsed.tz(
      timezoneName,
    )

    return (
      localTime.format(
        'MMM D, YYYY - hh:mm A',
      ) +
      ` (UTC${localTime.format('Z')})`
    )

  } catch {

    return 'Invalid timezone'

  }
}
