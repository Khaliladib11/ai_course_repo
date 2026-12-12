// Turn a number of seconds into a short human phrase, like "3.2 days".
export function human(sec) {
  if (sec < 1) return 'instantly'
  const units = [['years', 31557600], ['days', 86400], ['hours', 3600], ['minutes', 60], ['seconds', 1]]
  if (sec > 31557600 * 1e9) return 'billions of years+'
  for (const [name, s] of units) {
    if (sec >= s) {
      const v = sec / s
      return `${v >= 1e6 ? v.toExponential(1) : v >= 100 ? Math.round(v).toLocaleString() : v.toFixed(1)} ${name}`
    }
  }
}

// Large counts in a readable form: 1.2 million, 3.4 billion.
export function bigNumber(n) {
  const units = [[1e12, 'trillion'], [1e9, 'billion'], [1e6, 'million']]
  for (const [v, name] of units) if (n >= v) return `${(n / v).toFixed(n / v >= 100 ? 0 : 1)} ${name}`
  return Math.round(n).toLocaleString()
}
