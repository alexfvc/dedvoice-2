const NUMEROS: Record<string, number> = {
  zero: 0, um: 1, uma: 1, dois: 2, duas: 2, tres: 3, quatro: 4, cinco: 5,
  seis: 6, sete: 7, oito: 8, nove: 9, dez: 10, onze: 11, doze: 12,
  treze: 13, catorze: 14, quatorze: 14, quinze: 15, dezesseis: 16,
  dezessete: 17, dezoito: 18, dezenove: 19, vinte: 20,
  trinta: 30, quarenta: 40, cinquenta: 50, sessenta: 60,
  setenta: 70, oitenta: 80, noventa: 90, cem: 100,
}

// Sufixos em ordem de especificidade: mais específico primeiro para evitar match parcial
const SUFIXOS_FRACAO: [string, number][] = [
  [' e tres quartos', 0.75],
  [' e um quarto', 0.25],
  [' virgula cinco', 0.5],
  [' ponto cinco', 0.5],
  [' e meia', 0.5],
  [' e meio', 0.5],
]

function _norm(s: string): string {
  return s.trim().toLowerCase()
    .normalize('NFD')
    .replace(/\p{Mn}/gu, '')   // remove diacríticos (á→a, ç→c, etc.)
    .replace(/[.,!?;:]+$/, '')  // remove pontuação final
    .replace(/\s+/g, ' ')
    .trim()
}

function _lookupBase(s: string): number | null {
  const val = NUMEROS[s]
  if (val !== undefined) return val
  // Base numérica após remoção de sufixo: "7 e meio" → s="7"
  if (/^\d+$/.test(s)) return parseInt(s, 10)
  // Compostos: "vinte e cinco" → 25, "trinta e tres" → 33
  const idx = s.indexOf(' e ')
  if (idx !== -1) {
    const dez = NUMEROS[s.slice(0, idx)]
    const unit = NUMEROS[s.slice(idx + 3)]
    if (dez !== undefined && unit !== undefined) return dez + unit
  }
  return null
}

/**
 * Converte uma string de número (por extenso ou dígitos) em number.
 * Aceita: dígitos ("7", "7,5", "7.5"), mistos ("7 vírgula 5"),
 * e formas por extenso ("sete e meio", "nove vírgula cinco", "vinte e cinco").
 * Retorna null se não reconhece o formato.
 */
export function parsearNumero(raw: string): number | null {
  if (!raw.trim()) return null

  // Colapsa "7, 5" → "7.5" (Chrome pode separar os dígitos decimais com espaço)
  const rawNorm = raw.trim().replace(/(\d)\s*,\s*(\d)/g, '$1.$2')

  // 1. Forma numérica pura: "7", "7.5", "7,5", "10"
  const purNum = rawNorm.replace(',', '.')
  if (/^-?\d+(\.\d+)?$/.test(purNum)) return parseFloat(purNum)

  // 2. Forma mista dígito + palavra: "7 vírgula 5", "7 ponto 5"
  const mixNum = rawNorm
    .replace(/\s*v[ií]rgula\s*/gi, ',')
    .replace(/\s*ponto\s*/gi, '.')
    .replace(',', '.')
  if (/^-?\d+(\.\d+)?$/.test(mixNum)) return parseFloat(mixNum)

  // 3. Forma por extenso com normalização de acentos
  let s = _norm(raw)
  let fracao = 0
  for (const [suf, val] of SUFIXOS_FRACAO) {
    if (s.endsWith(suf)) {
      fracao = val
      s = s.slice(0, -suf.length).trim()
      break
    }
  }
  const base = _lookupBase(s)
  return base !== null ? base + fracao : null
}

/**
 * Converte uma linha transcrita no formato "Nome, nota" em "Nome;Nota" (CSV).
 * Aceita vírgula literal ou a palavra "vírgula" como separador entre nome e nota.
 * Retorna null se a linha não puder ser parseada (sem separador ou nota inválida).
 */
export function parsearEntrada(linha: string): string | null {
  if (!linha.trim()) return null

  // Substitui o separador oral " vírgula " por vírgula literal.
  // Requer espaços em ambos os lados para não afetar palavras que contenham
  // "vírgula" como parte interna (caso raro, mas possível em nomes compostos).
  const normalizada = linha.trim().replace(/ v[ií]rgula /gi, ',')

  const idx = normalizada.indexOf(',')
  if (idx < 0) return null

  const nome = normalizada.slice(0, idx).trim()
  const notaStr = normalizada.slice(idx + 1).trim()

  if (!nome || !notaStr) return null

  const nota = parsearNumero(notaStr)
  if (nota === null) return null

  return `${nome};${nota}`
}
