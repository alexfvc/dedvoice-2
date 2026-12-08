import './SkeletonTable.css'

const LARGURAS = [75, 60, 85, 50, 70]

export function SkeletonTable() {
  return (
    <div className="skeleton-wrapper">
      {LARGURAS.map((w, i) => (
        <div key={i} className="skeleton-row">
          <div className="skeleton-cell" style={{ width: '5%' }} />
          <div className="skeleton-cell" style={{ width: `${w}%` }} />
          <div className="skeleton-cell" style={{ width: '10%' }} />
          <div className="skeleton-cell" style={{ width: '8%' }} />
        </div>
      ))}
    </div>
  )
}
