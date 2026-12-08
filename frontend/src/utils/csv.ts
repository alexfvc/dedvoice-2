import type { NotaItem } from '../types'

function _detectarSeparador(text: string): ';' | ',' | '\t' {
  const linhas = text.split('\n').map(l => l.trim()).filter(Boolean).slice(0, 3)
  for (const sep of [';', '\t', ','] as const) {
    if (linhas.some(l => l.includes(sep))) return sep
  }
  return ';'
}

export function parseCsv(text: string): NotaItem[] {
  const sep = _detectarSeparador(text)
  return text
    .split('\n')
    .map(l => l.trim())
    .filter(l => l.includes(sep))
    .flatMap(l => {
      const [nome, notaStr] = l.split(sep, 2)
      const nota = parseFloat(notaStr.replace(',', '.'))
      return isNaN(nota) ? [] : [{ nome: nome.trim(), nota }]
    })
}
