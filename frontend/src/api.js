import { useEffect, useState } from 'react'

export async function api(path, body) {
  const res = await fetch(`/api${path}`, body === undefined ? {} : {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
  })
  const data = await res.json()
  if (!res.ok) {
    const msg = typeof data.detail === 'string' ? data.detail : data.detail?.[0]?.msg || 'Request failed'
    throw new Error(msg)
  }
  return data
}

// Calls the API whenever `body` changes (debounced), returns { data, error }.
export function useApi(path, body, delay = 200) {
  const [data, setData] = useState(null)
  const [error, setError] = useState(null)
  const key = JSON.stringify(body)
  useEffect(() => {
    let live = true
    const t = setTimeout(() => {
      api(path, body)
        .then(d => { if (live) { setData(d); setError(null) } })
        .catch(e => { if (live) setError(e.message) })
    }, delay)
    return () => { live = false; clearTimeout(t) }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [path, key])
  return { data, error }
}
