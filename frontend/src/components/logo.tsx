// The LocSim mark: four crop marks around a point. Drawn in currentColor so it follows the theme.

import type { SVGProps } from "react"

export function Logo(props: SVGProps<SVGSVGElement>) {
  return (
    <svg viewBox="7 7 18 18" fill="none" aria-hidden="true" {...props}>
      <path
        d="M8 13V8h5M19 8h5v5M24 19v5h-5M13 24H8v-5"
        stroke="currentColor"
        strokeWidth={2}
        strokeLinecap="square"
      />
      <circle cx={16} cy={16} r={3} fill="currentColor" />
    </svg>
  )
}
