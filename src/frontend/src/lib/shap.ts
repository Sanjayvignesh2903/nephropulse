export interface ShapBar {
  feature: string
  value: number
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value)
}

/**
 * Accepts the shapes `top_global_shap_features` has shown up as:
 * an array of objects, an array of [feature, value] tuples, or a key/value object.
 * Returns null when the payload is not one of those.
 */
export function parseGlobalShap(input: unknown): ShapBar[] | null {
  if (Array.isArray(input)) {
    const bars: ShapBar[] = []
    for (const item of input) {
      if (Array.isArray(item) && typeof item[0] === 'string' && typeof item[1] === 'number') {
        bars.push({ feature: item[0], value: item[1] })
        continue
      }
      if (!isRecord(item)) continue
      const feature =
        typeof item.feature === 'string' ? item.feature : typeof item.name === 'string' ? item.name : null
      const numeric = Object.entries(item).find(
        ([key, value]) => key !== 'feature' && key !== 'name' && typeof value === 'number',
      )
      if (feature && numeric && typeof numeric[1] === 'number') {
        bars.push({ feature, value: numeric[1] })
      }
    }
    return bars.length > 0 ? bars : null
  }
  if (isRecord(input)) {
    const bars = Object.entries(input)
      .filter((entry): entry is [string, number] => typeof entry[1] === 'number')
      .map(([feature, value]) => ({ feature, value }))
    return bars.length > 0 ? bars : null
  }
  return null
}

export function sharedNumericKeys(
  left: Record<string, unknown>,
  right: Record<string, unknown>,
): string[] {
  return Object.keys(left).filter((key) => {
    const a = left[key]
    const b = right[key]
    return typeof a === 'number' && Number.isFinite(a) && typeof b === 'number' && Number.isFinite(b)
  })
}

export function readNumber(record: Record<string, unknown>, key: string): number | null {
  const value = record[key]
  return typeof value === 'number' && Number.isFinite(value) ? value : null
}
