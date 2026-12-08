import axios from 'axios'
import type { Turma, Aluno, NotaItem, MatchResult, PreviewResponse, LancarResponse, TokenStatus, CaptureStatus } from '../types'

const api = axios.create({ baseURL: import.meta.env.VITE_API_URL, timeout: 10_000 })

export async function registrarToken(token: string): Promise<TokenStatus> {
  const { data } = await api.post<TokenStatus>('/token', { token })
  return data
}

export async function getTokenStatus(): Promise<TokenStatus> {
  const { data } = await api.get<TokenStatus>('/token/status')
  return data
}

export async function iniciarCaptura(): Promise<void> {
  await api.post('/token/iniciar')
}

export async function getCaptureStatus(): Promise<CaptureStatus> {
  const { data } = await api.get<CaptureStatus>('/token/captura/status')
  return data
}

export async function fecharBrowser(): Promise<void> {
  await api.post('/token/fechar')
}

export async function listarTurmas(): Promise<Turma[]> {
  const { data } = await api.get<Turma[]>('/turmas')
  return data
}

export async function listarAlunos(params: {
  idTurma: number
  idDisciplina: number
  idEtapa: number
  idPeriodo?: number | null
}): Promise<Aluno[]> {
  const { data } = await api.get<Aluno[]>('/alunos', { params })
  return data
}

export async function previewNotas(params: {
  turma: string
  disciplina: string
  notas: NotaItem[]
  descricao?: string
  valor?: number
}): Promise<PreviewResponse> {
  const { data } = await api.post<PreviewResponse>('/notas/preview', params)
  return data
}

export async function lancarNotas(params: {
  ids: Record<string, unknown>
  id_atividade: number
  matches: MatchResult[]
  dry_run?: boolean
}): Promise<LancarResponse> {
  const { data } = await api.post<LancarResponse>('/notas/lancar', params)
  return data
}

export async function exportarRelatorioXlsx(): Promise<void> {
  const res = await api.get('/relatorio/exportar-xlsx', {
    responseType: 'blob',
    timeout: 120_000,
  })
  const url = URL.createObjectURL(res.data as Blob)
  const a = document.createElement('a')
  a.href = url
  a.download = `relatorio_notas_${new Date().toISOString().slice(0, 10)}.xlsx`
  document.body.appendChild(a)
  a.click()
  document.body.removeChild(a)
  URL.revokeObjectURL(url)
}

export async function exportarRelatorioTurmaXlsx(params: {
  idTurma: number
  idDisciplina: number
  idEtapa: number
  nomeTurma: string
  nomeDisciplina: string
}): Promise<void> {
  const res = await api.get('/relatorio/exportar-xlsx', {
    responseType: 'blob',
    timeout: 30_000,
    params,
  })
  const nomeSafe = params.nomeTurma.replace(/[^\w\-]/g, '_')
  const url = URL.createObjectURL(res.data as Blob)
  const a = document.createElement('a')
  a.href = url
  a.download = `relatorio_${nomeSafe}_${new Date().toISOString().slice(0, 10)}.xlsx`
  document.body.appendChild(a)
  a.click()
  document.body.removeChild(a)
  URL.revokeObjectURL(url)
}
