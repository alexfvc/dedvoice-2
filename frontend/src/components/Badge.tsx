import type { ReactNode } from 'react'
import './Badge.css'

interface Props {
  variant: 'success' | 'warning' | 'danger'
  children: ReactNode
}

export function Badge({ variant, children }: Props) {
  return <span className={`badge badge--${variant}`}>{children}</span>
}
