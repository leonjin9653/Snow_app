import { useCallback, useEffect, useState } from 'react'

// Keeps the selected resort in the address bar as ?resort=slug, so links can be shared
// and the browser's Back and Forward buttons work. No router library needed.
function readSlug() {
  return new URLSearchParams(window.location.search).get('resort')
}

export function useSelectedSlug() {
  const [slug, setSlug] = useState(readSlug)

  useEffect(() => {
    const onPopState = () => setSlug(readSlug())
    window.addEventListener('popstate', onPopState)
    return () => window.removeEventListener('popstate', onPopState)
  }, [])

  const select = useCallback((next) => {
    const url = new URL(window.location.href)
    if (next) url.searchParams.set('resort', next)
    else url.searchParams.delete('resort')
    window.history.pushState(null, '', url)
    setSlug(next)
  }, [])

  return [slug, select]
}
