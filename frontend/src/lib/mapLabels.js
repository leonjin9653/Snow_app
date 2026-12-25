// Picks which side of its dot each resort's name sign goes on, so signs don't cover
// each other. Works in screen pixels at the current zoom. Greedy: each sign takes the
// first side (right, left, above, below) that doesn't overlap a sign already placed.

export const SIDES = ['right', 'left', 'above', 'below']
export const SIGN_HEIGHT = 24
const OFFSET = 12 // gap between the dot and the sign (room for the little post)

// Rough width of a sign in pixels (condensed type is narrow)
export function estimateSignWidth(name) {
  return Math.round(name.length * 7.2) + 18
}

function boxFor({ x, y, width }, side) {
  const h = SIGN_HEIGHT
  switch (side) {
    case 'right':
      return { left: x + OFFSET, right: x + OFFSET + width, top: y - h / 2, bottom: y + h / 2 }
    case 'left':
      return { left: x - OFFSET - width, right: x - OFFSET, top: y - h / 2, bottom: y + h / 2 }
    case 'above':
      return { left: x - width / 2, right: x + width / 2, top: y - OFFSET - h, bottom: y - OFFSET }
    default: // below
      return { left: x - width / 2, right: x + width / 2, top: y + OFFSET, bottom: y + OFFSET + h }
  }
}

function overlaps(a, b, pad = 3) {
  return (
    a.left < b.right + pad &&
    a.right + pad > b.left &&
    a.top < b.bottom + pad &&
    a.bottom + pad > b.top
  )
}

// items: [{ slug, x, y, width }] -> { slug: side }
export function placeLabels(items) {
  const dots = items.map(({ x, y }) => ({ left: x - 5, right: x + 5, top: y - 5, bottom: y + 5 }))
  const placed = []
  const sides = {}

  for (const item of items) {
    const obstacles = [...placed, ...dots.filter((_, i) => items[i] !== item)]
    // First side with no overlap; if every side overlaps, the side with the fewest
    let chosen = SIDES[0]
    let fewest = Infinity
    for (const side of SIDES) {
      const box = boxFor(item, side)
      const clashes = obstacles.filter((other) => overlaps(box, other)).length
      if (clashes < fewest) {
        chosen = side
        fewest = clashes
      }
      if (clashes === 0) break
    }
    sides[item.slug] = chosen
    placed.push(boxFor(item, chosen))
  }
  return sides
}
