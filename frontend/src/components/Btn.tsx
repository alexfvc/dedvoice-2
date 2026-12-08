import type { ReactNode } from 'react'
import './Btn.css'

interface Props {
  onClick: () => void
  children: ReactNode
  loading?: boolean
  disabled?: boolean
  secondary?: boolean
  danger?: boolean
}

export function Btn({ onClick, children, loading, disabled, secondary, danger }: Props) {
  const variant = danger ? 'danger' : secondary ? 'secondary' : 'primary'
  return (
    <button onClick={onClick} disabled={loading || disabled} className={`btn btn--${variant}`}>
      {loading ? 'Aguarde...' : children}
    </button>
  )
}
