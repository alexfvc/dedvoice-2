export interface Turma {
  turma: string
  disciplina: string
  idTurma: number
  idDisciplina: number
  idEtapa: number
  idPeriodo: number | null
}

export interface Aluno {
  nomeAluno: string
  idAluno: number | null
}

export interface NotaItem {
  nome: string
  nota: number
}

export interface MatchResult {
  nome_api: string
  nome_prof: string | null
  nota: number | null
  score: number
  flag: 'OK' | '~' | '!'
  realizado: boolean
}

export interface PreviewResponse {
  matches: MatchResult[]
  ids: Record<string, unknown>
  id_atividade: number | null
  n_ok: number
  n_incerto: number
  n_nao_realizado: number
  nomes_sem_match: string[]
}

export interface LancarResponse {
  sucesso: boolean
  n_lancados: number
  n_nao_realizados: number
  mensagem: string
}

export interface TokenStatus {
  valid: boolean
  seconds_remaining: number
  expires_at: string | null
}

export interface CaptureStatus {
  running: boolean
  message: string
  success: boolean
  browser_open: boolean
  token_valid: boolean
  seconds_remaining: number
}
