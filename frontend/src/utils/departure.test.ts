import { describe, expect, it } from 'vitest'
import { normalizeTimezone, resolveDeparture } from './departure'

describe('journey timezone', () => {
  it.each([
    ['Asia/Calcutta', 'Asia/Kolkata'],
    ['Canada/Pacific', 'America/Vancouver'],
    ['Etc/UCT', 'UTC'],
  ])('normalizes %s to %s', (alias, canonical) => {
    expect(normalizeTimezone(alias)).toBe(canonical)
  })

  it('converts winter departure time and rejects DST gaps and overlaps', () => {
    expect(resolveDeparture('2026-12-17T06:15', 'America/Los_Angeles')).toBe('2026-12-17T14:15:00.000Z')
    expect(() => resolveDeparture('2026-03-08T02:30', 'America/New_York')).toThrow('does not exist')
    expect(() => resolveDeparture('2026-11-01T01:30', 'America/New_York')).toThrow('ambiguous')
  })
})
