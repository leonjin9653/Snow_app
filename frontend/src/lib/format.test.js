import { describe, expect, it } from 'vitest'
import {
  dailySummaries,
  formatCm,
  formatCount,
  formatReportTime,
  formatTemp,
  isStale,
  snowIntensity,
  sortResorts,
  statusOf,
} from './format.js'

// December in Toronto is UTC-5, so 12:40 UTC = 7:40 am Toronto
const NOW = new Date('2026-12-26T15:40:00Z') // 10:40 am Toronto

describe('formatReportTime', () => {
  it('shows the Toronto clock time and how long ago, for today', () => {
    expect(formatReportTime('2026-12-26T12:40:00Z', NOW)).toBe('7:40 am, 3 h ago')
  })

  it('adds the date when the report is from an earlier Toronto day', () => {
    expect(formatReportTime('2026-12-24T22:15:00Z', NOW)).toBe('Dec 24, 5:15 pm, 41 h ago')
  })

  it('treats 1 am UTC as the previous evening in Toronto', () => {
    // 01:00 UTC Dec 26 = 8:00 pm Dec 25 in Toronto, a different day from NOW
    expect(formatReportTime('2026-12-26T01:00:00Z', NOW)).toBe('Dec 25, 8:00 pm, 14 h ago')
  })

  it('says minutes and "just now" for fresh reports', () => {
    expect(formatReportTime('2026-12-26T15:10:00Z', NOW)).toBe('10:10 am, 30 min ago')
    expect(formatReportTime('2026-12-26T15:40:00Z', NOW)).toBe('10:40 am, just now')
  })

  it('switches to days after 48 hours', () => {
    expect(formatReportTime('2026-12-22T15:40:00Z', NOW)).toBe('Dec 22, 10:40 am, 4 days ago')
  })
})

describe('isStale', () => {
  it('is false up to 36 hours and true after', () => {
    expect(isStale('2026-12-25T03:40:00Z', NOW)).toBe(false) // exactly 36 h
    expect(isStale('2026-12-25T03:39:00Z', NOW)).toBe(true)
  })
})

describe('sortResorts', () => {
  const resort = (name, status) => ({
    name,
    latest_report: status ? { status } : null,
  })

  it('puts open resorts first, then sorts A–Z', () => {
    const sorted = sortResorts([
      resort('Moonstone', 'closed'),
      resort('Snow Valley', 'open'),
      resort('Blue Mountain', null),
      resort('Horseshoe', 'open'),
      resort('Chicopee', 'unknown'),
    ])
    expect(sorted.map((r) => r.name)).toEqual([
      'Horseshoe',
      'Snow Valley',
      'Blue Mountain',
      'Chicopee',
      'Moonstone',
    ])
  })

  it('does not change the original array', () => {
    const list = [resort('B', null), resort('A', null)]
    sortResorts(list)
    expect(list[0].name).toBe('B')
  })
})

describe('statusOf', () => {
  it('is "none" when there is no report', () => {
    expect(statusOf({ latest_report: null })).toBe('none')
    expect(statusOf({ latest_report: { status: 'open' } })).toBe('open')
  })
})

describe('snowIntensity', () => {
  it('maps snowfall per hour to three levels', () => {
    expect(snowIntensity(null)).toBe(null)
    expect(snowIntensity(0)).toBe(null)
    expect(snowIntensity(0.1)).toBe('light')
    expect(snowIntensity(0.5)).toBe('moderate')
    expect(snowIntensity(2)).toBe('heavy')
  })
})

describe('number formatting', () => {
  it('keeps missing values as null, never 0', () => {
    expect(formatCm(null)).toBe(null)
    expect(formatCount(null, 20)).toBe(null)
  })

  it('formats temperatures with a real minus sign and no "-0"', () => {
    expect(formatTemp(-2.6)).toBe('−3°C')
    expect(formatTemp(-0.4)).toBe('0°C')
    expect(formatTemp(4.5)).toBe('5°C')
    expect(formatTemp(null)).toBe(null)
  })

  it('rounds centimetres sensibly', () => {
    expect(formatCm(0)).toBe('0 cm')
    expect(formatCm(0.35)).toBe('0.4 cm')
    expect(formatCm(12.6)).toBe('13 cm')
    expect(formatCount(14, 20)).toBe('14 of 20')
  })
})

describe('dailySummaries', () => {
  const hour = (iso, temp, snow, wind) => ({
    valid_at: iso,
    temperature_c: temp,
    precipitation_mm: null,
    snowfall_cm: snow,
    wind_kmh: wind,
  })

  it('groups hours by Toronto day, not UTC day', () => {
    const forecast = [
      hour('2026-12-26T20:00:00Z', -2, 0.5, 10), // 3 pm Dec 26
      hour('2026-12-27T03:00:00Z', -6, 1.0, 25), // 10 pm Dec 26 (UTC says Dec 27)
      hour('2026-12-27T15:00:00Z', -4, 2.0, 15), // 10 am Dec 27
      hour('2026-12-28T15:00:00Z', 1, null, null), // Dec 28
      hour('2026-12-29T15:00:00Z', 0, 0, 5), // Dec 29, past the 3-day cut
    ]
    const days = dailySummaries(forecast, NOW)

    expect(days).toHaveLength(3)
    expect(days[0]).toEqual({
      date: '2026-12-26',
      label: 'Today',
      snowfall_cm: 1.5,
      high_c: -2,
      low_c: -6,
      peak_wind_kmh: 25,
    })
    expect(days[1].label).toBe('Tomorrow')
    expect(days[1].snowfall_cm).toBe(2)
    expect(days[2].label).toBe('Monday')
    expect(days[2].snowfall_cm).toBe(null) // all missing stays missing
    expect(days[2].peak_wind_kmh).toBe(null)
  })

  it('returns nothing for an empty forecast', () => {
    expect(dailySummaries([], NOW)).toEqual([])
  })
})
