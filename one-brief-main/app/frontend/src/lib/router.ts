/**
 * Hash routing, hand-rolled.
 *
 * Three screens and one parameterised route do not justify a router dependency, but they do
 * need real URLs: a campaign in the gallery has to open in the workspace, the back button
 * has to work, and a reload must not drop you on the empty brief form.
 */

import { useEffect, useState } from 'react'

export type Route =
  | { name: 'brief'; briefId?: string }
  | { name: 'campaigns' }
  | { name: 'brand' }

const routePath = (route: Route): string => {
  if (route.name === 'brief') return route.briefId ? `#/brief/${route.briefId}` : '#/brief'
  return `#/${route.name}`
}

function parse(hash: string): Route {
  const parts = hash.replace(/^#\/?/, '').split('/').filter(Boolean)
  if (parts[0] === 'campaigns') return { name: 'campaigns' }
  if (parts[0] === 'brand') return { name: 'brand' }
  if (parts[0] === 'brief') return { name: 'brief', briefId: parts[1] }
  return { name: 'brief' }
}

export function navigate(route: Route) {
  const next = routePath(route)
  if (window.location.hash !== next) window.location.hash = next
}

export function useRoute(): Route {
  const [route, setRoute] = useState<Route>(() => parse(window.location.hash))

  useEffect(() => {
    const onChange = () => {
      setRoute(parse(window.location.hash))
      window.scrollTo({ top: 0 })
    }
    window.addEventListener('hashchange', onChange)
    return () => window.removeEventListener('hashchange', onChange)
  }, [])

  return route
}
