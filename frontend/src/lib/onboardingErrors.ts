/** Parse DRF error payload after complete / answers requests. */

export function extractMissingQuestionIds(data: unknown): number[] {
  if (!data || typeof data !== 'object') return []
  const o = data as Record<string, unknown>
  if (!Array.isArray(o.missing_question_ids)) return []
  return o.missing_question_ids
    .map((x) => Number(x))
    .filter((n) => Number.isFinite(n) && n > 0)
}

export function formatApiErrorBody(data: unknown, fallback: string): string {
  if (!data || typeof data !== 'object') return fallback
  const o = data as Record<string, unknown>
  if (typeof o.detail === 'string') return o.detail
  if (Array.isArray(o.detail)) return o.detail.map(String).join(' ')
  if (typeof o.detail === 'object' && o.detail !== null) {
    const d = o.detail as Record<string, unknown>
    const parts: string[] = []
    for (const v of Object.values(d)) {
      if (Array.isArray(v)) parts.push(v.map(String).join(' '))
      else if (v != null) parts.push(String(v))
    }
    if (parts.length) return parts.join(' ')
  }
  const nonField = o.non_field_errors
  if (Array.isArray(nonField)) return nonField.map(String).join(' ')
  return fallback
}

export function formatFieldErrors(data: unknown): string | null {
  if (!data || typeof data !== 'object') return null
  const o = data as Record<string, unknown>
  const skip = new Set(['detail', 'missing_question_ids', 'non_field_errors'])
  const parts: string[] = []
  for (const [k, v] of Object.entries(o)) {
    if (skip.has(k)) continue
    if (Array.isArray(v)) parts.push(`${k}: ${v.map(String).join(' ')}`)
    else if (v != null) parts.push(`${k}: ${String(v)}`)
  }
  return parts.length ? parts.join(' ') : null
}
