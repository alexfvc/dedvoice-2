import { useState } from 'react'
import type { Aluno } from '../types'
import './TabelaAlunos.css'

interface Props {
  alunos: Aluno[]
}

export function TabelaAlunos({ alunos }: Props) {
  const [filtro, setFiltro] = useState('')

  const filtrados = filtro.trim()
    ? alunos.filter(a => a.nomeAluno.toLowerCase().includes(filtro.toLowerCase()))
    : alunos

  return (
    <div className="tabela-alunos">
      <div className="tabela-alunos__cabecalho">
        <input
          value={filtro}
          onChange={e => setFiltro(e.target.value)}
          placeholder="Filtrar por nome…"
          className="field-input tabela-alunos__busca"
        />
        <span className="tabela-alunos__contagem">
          {filtrados.length !== alunos.length
            ? `${filtrados.length} de ${alunos.length}`
            : `${alunos.length} aluno${alunos.length !== 1 ? 's' : ''}`}
        </span>
      </div>

      {filtrados.length === 0 ? (
        <p className="tabela-alunos__vazio">Nenhum aluno encontrado.</p>
      ) : (
        <ol className="tabela-alunos__lista">
          {filtrados.map((a, i) => (
            <li key={a.idAluno ?? i} className="tabela-alunos__item">
              {a.nomeAluno}
            </li>
          ))}
        </ol>
      )}
    </div>
  )
}
