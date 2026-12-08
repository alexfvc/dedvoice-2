import type { ReactNode } from 'react'
import './Card.css'

interface Props {
  title: string
  children: ReactNode
}

export function Card({ title, children }: Props) {
  return (
    <div className="card">
      <h2 className="card__title">{title}</h2>
      {children}
    </div>
  )
}
