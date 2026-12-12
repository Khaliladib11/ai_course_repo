import { useEffect, useState } from 'react'

// GET when `body` is undefined, POST otherwise, unless `method` is given.
export async function api(path, body, method) {
  const opts = { method: method || (body === undefined ? 'GET' : 'POST') }
  if (body !== undefined) {
    opts.headers = { 'Content-Type': 'application/json' }
    opts.body = JSON.stringify(body)
  }
  const res = await fetch(`/api${path}`, opts)
  let data
  try {
    data = await res.json()
  } catch {
    // A plain-text 500 (or a proxy error page) isn't JSON.
    throw new Error(res.ok ? 'The server sent a response that could not be read' : 'Something went wrong on the server')
  }
  if (!res.ok) {
    const msg = typeof data?.detail === 'string' ? data.detail : data?.detail?.[0]?.msg || 'Request failed'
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
