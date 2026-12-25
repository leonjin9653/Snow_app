import { describe, expect, it } from 'vitest'
import { placeLabels } from './mapLabels.js'

describe('placeLabels', () => {
  it('puts a lone sign on the right', () => {
    expect(placeLabels([{ slug: 'a', x: 100, y: 100, width: 80 }])).toEqual({ a: 'right' })
  })

  it('moves the second of two near-identical points to another side', () => {
    // Like Dagmar and Lakeridge: 5 px apart at the starting zoom
    const sides = placeLabels([
      { slug: 'lakeridge', x: 500, y: 300, width: 90 },
      { slug: 'dagmar', x: 501, y: 305, width: 80 },
    ])
    expect(sides.lakeridge).toBe('right')
    expect(sides.dagmar).not.toBe('right')
  })

  it('keeps signs that are far apart on the right', () => {
    const sides = placeLabels([
      { slug: 'a', x: 100, y: 100, width: 80 },
      { slug: 'b', x: 100, y: 200, width: 80 },
    ])
    expect(sides).toEqual({ a: 'right', b: 'right' })
  })

  it('picks the side with the fewest overlaps when none is free', () => {
    // Like Lakeridge: Dagmar's dot just below, Brimacombe's dot to the right,
    // Dagmar's sign on the left
    const sides = placeLabels([
      { slug: 'dagmar', x: 500, y: 305, width: 90 },
      { slug: 'brimacombe', x: 540, y: 300, width: 80 },
      { slug: 'lakeridge', x: 500, y: 300, width: 90 },
    ])
    expect(sides.lakeridge).toBe('above')
  })

  it("does not cover another resort's dot", () => {
    // b's dot sits just right of a, so a's sign can't go right
    const sides = placeLabels([
      { slug: 'a', x: 100, y: 100, width: 80 },
      { slug: 'b', x: 140, y: 100, width: 80 },
    ])
    expect(sides.a).not.toBe('right')
  })
})
