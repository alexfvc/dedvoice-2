import { useState } from 'react'
import type { MatchResult } from '../types'
import { formatNota } from '../utils/formatacao'
import './MatchingTable.css'

interface Props {
  matches: MatchResult[]
  onChange: (updated: MatchResult[]) => void
}

const flagClass: Record<string, string> = {
  OK: 'flag--ok',
  '~': 'flag--incerto',
  '!': 'flag--erro',
}

export function MatchingTable({ matches, onChange }: Props) {
  const [editing, setEditing] = useState<number | null>(null)
  const [editNota, setEditNota] = useState('')

  function toggleRealizado(i: number) {
    onChange(matches.map((m, idx) => idx === i ? { ...m, realizado: !m.realizado } : m))
  }

  function startEdit(i: number, nota: number | null) {
    setEditing(i)
    setEditNota(nota !== null ? String(nota) : '')
  }

  function commitEdit(i: number) {
    const val = parseFloat(editNota.replace(',', '.'))
    onChange(matches.map((m, idx) => idx === i ? { ...m, nota: isNaN(val) ? m.nota : val } : m))
    setEditing(null)
  }

  return (
    <div className="table-wrapper">
      <table className="matching-table">
        <thead>
          <tr>
            <th>Flag</th>
            <th>Nome no DED+</th>
            <th>Nome do professor</th>
            <th>Nota</th>
            <th>Conf.</th>
            <th>Lançar</th>
          </tr>
        </thead>
        <tbody>
          {matches.map((m, i) => (
            <tr key={m.nome_api} className={m.realizado ? undefined : 'row-disabled'}>
              <td>
                <span className={`flag ${flagClass[m.flag] ?? ''}`}>[{m.flag}]</span>
              </td>
              <td>{m.nome_api}</td>
              <td>{m.nome_prof ?? '—'}</td>
              <td>
                {editing === i ? (
                  <input
                    autoFocus
                    value={editNota}
                    onChange={e => setEditNota(e.target.value)}
                    onBlur={() => commitEdit(i)}
                    onKeyDown={e => e.key === 'Enter' && commitEdit(i)}
                    className="nota-input"
                  />
                ) : (
                  <button
                    className={`nota-editable${m.nota !== null && m.nota < 6 ? ' nota-baixa' : ''}`}
                    onClick={() => startEdit(i, m.nota)}
                  >
                    {formatNota(m.nota)}
                  </button>
                )}
              </td>
              <td className="conf-score">{(m.score * 100).toFixed(0)}%</td>
              <td>
                <input
                  type="checkbox"
                  checked={m.realizado}
                  onChange={() => toggleRealizado(i)}
                  aria-label={`Lançar nota para ${m.nome_api}`}
                />
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
