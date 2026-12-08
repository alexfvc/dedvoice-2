import { useState, useEffect, useCallback } from 'react'
import { toast } from 'sonner'
import {
  registrarToken, getTokenStatus, iniciarCaptura, getCaptureStatus,
  fecharBrowser, listarTurmas, listarAlunos, previewNotas, lancarNotas,
  exportarRelatorioXlsx, exportarRelatorioTurmaXlsx,
} from '../api/client'
import { MatchingTable } from '../components/MatchingTable'
import { TabelaAlunos } from '../components/TabelaAlunos'
import { BotaoDitar } from '../components/BotaoDitar'
import { Btn } from '../components/Btn'
import { Card } from '../components/Card'
import { Badge } from '../components/Badge'
import { SkeletonTable } from '../components/SkeletonTable'
import { extrairErro, is401 } from '../utils/erros'
import { formatTempo } from '../utils/formatacao'
import { parseCsv } from '../utils/csv'
import { parsearMultiplos } from '../utils/fala'
import type { Turma, Aluno, MatchResult, PreviewResponse, TokenStatus, CaptureStatus } from '../types'
import './Home.css'

type Step = 'inicio' | 'turma' | 'alunos' | 'preview' | 'done'

export function Home() {
  const [step, setStep] = useState<Step>('inicio')
  const [tokenInput, setTokenInput] = useState('')
  const [tokenStatus, setTokenStatus] = useState<TokenStatus | null>(null)
  const [captureStatus, setCaptureStatus] = useState<CaptureStatus | null>(null)
  const [polling, setPolling] = useState(false)
  const [manualOpen, setManualOpen] = useState(false)
  const [turmas, setTurmas] = useState<Turma[]>([])
  const [turmaId, setTurmaId] = useState(0)
  const [csvText, setCsvText] = useState('')
  const [descricao, setDescricao] = useState('AVALIAÇÃO TRIMESTRAL')
  const [valor, setValor] = useState(10)
  const [preview, setPreview] = useState<PreviewResponse | null>(null)
  const [matches, setMatches] = useState<MatchResult[]>([])
  const [loading, setLoading] = useState(false)
  const [loadingRelatorio, setLoadingRelatorio] = useState(false)
  const [loadingRelatorioTurma, setLoadingRelatorioTurma] = useState(false)
  const [resultado, setResultado] = useState('')
  const [alunos, setAlunos] = useState<Aluno[]>([])

  const refreshStatus = useCallback(async () => {
    try {
      const status = await getTokenStatus()
      setTokenStatus(status)
      if (!status.valid && step !== 'inicio') {
        toast.warning('Sessão encerrada. Clique em Iniciar para reconectar.')
        setStep('inicio')
      }
    } catch { /* backend fora do ar */ }
  }, [step])

  useEffect(() => {
    // oxlint-disable-next-line react/set-state-in-effect -- refreshStatus é async; setState ocorre após await, fora do ciclo síncrono do efeito
    refreshStatus()
    const id = setInterval(refreshStatus, 30_000)
    return () => clearInterval(id)
  }, [refreshStatus])

  useEffect(() => {
    if (!polling) return
    const id = setInterval(async () => {
      try {
        const cs = await getCaptureStatus()
        setCaptureStatus(cs)
        if (cs.token_valid) {
          setPolling(false)
          const data = await listarTurmas()
          setTurmas(data)
          setTurmaId(data[0]?.idTurma ?? 0)
          setTokenStatus({ valid: true, seconds_remaining: cs.seconds_remaining, expires_at: null })
          setStep('turma')
        } else if (!cs.running) {
          setPolling(false)
        }
      } catch { setPolling(false) }
    }, 2000)
    return () => clearInterval(id)
  }, [polling])

  async function conectar() {
    setCaptureStatus(null)
    try {
      await iniciarCaptura()
      setPolling(true)
    } catch (e: unknown) {
      toast.error(extrairErro(e, 'Não foi possível abrir o navegador. Verifique se o backend está rodando.'))
    }
  }

  async function registrarManual() {
    setLoading(true)
    try {
      const status = await registrarToken(tokenInput)
      setTokenStatus(status)
      const data = await listarTurmas()
      setTurmas(data)
      setTurmaId(data[0]?.idTurma ?? 0)
      setTokenInput('')
      setManualOpen(false)
      setStep('turma')
    } catch (e: unknown) {
      toast.error(extrairErro(e, 'Não foi possível registrar o token.'))
    } finally { setLoading(false) }
  }

  async function verificarSessao(): Promise<boolean> {
    try {
      const status = await getTokenStatus()
      if (!status.valid) {
        toast.warning('Sessão encerrada. Clique em Iniciar para reconectar.')
        setStep('inicio')
        return false
      }
      return true
    } catch {
      toast.error('Não foi possível verificar a sessão. Verifique se o backend está rodando.')
      return false
    }
  }

  async function gerarPreview() {
    setLoading(true)
    if (!await verificarSessao()) { setLoading(false); return }
    const turma = turmas.find(t => t.idTurma === turmaId) ?? turmas[0]
    const notas = parseCsv(csvText)
    if (!notas.length) {
      toast.error('Nenhuma nota lida. Verifique o formato (Nome;Nota).')
      setLoading(false)
      return
    }
    const invalidas = notas.filter(n => n.nota > valor)
    if (invalidas.length > 0) {
      const primeiros = invalidas.slice(0, 3).map(n => `"${n.nome}" (${n.nota})`).join(', ')
      const resto = invalidas.length > 3 ? ` +${invalidas.length - 3} mais` : ''
      toast.error(`Nota acima do valor máximo (${valor}): ${primeiros}${resto}`)
      setLoading(false)
      return
    }
    try {
      const data = await previewNotas({ turma: turma.turma, disciplina: turma.disciplina, notas, descricao, valor })
      setPreview(data); setMatches(data.matches); setStep('preview')
    } catch (e: unknown) {
      const msg = extrairErro(e, 'Erro ao gerar preview.')
      if (is401(e)) { toast.warning(msg); setStep('inicio') } else { toast.error(msg) }
    } finally { setLoading(false) }
  }

  async function buscarAlunos() {
    const turma = turmas.find(t => t.idTurma === turmaId) ?? turmas[0]
    setLoading(true)
    if (!await verificarSessao()) { setLoading(false); return }
    try {
      const data = await listarAlunos({
        idTurma: turma.idTurma,
        idDisciplina: turma.idDisciplina,
        idEtapa: turma.idEtapa,
        idPeriodo: turma.idPeriodo,
      })
      setAlunos(data)
      setStep('alunos')
    } catch (e: unknown) {
      const msg = extrairErro(e, 'Erro ao buscar alunos.')
      if (is401(e)) { toast.warning(msg); setStep('inicio') } else { toast.error(msg) }
    } finally { setLoading(false) }
  }

  function baixarTemplateCsv() {
    const conteudo = alunos.map(a => `${a.nomeAluno};`).join('\n')
    const blob = new Blob([String.fromCharCode(0xFEFF) + conteudo], { type: 'text/csv;charset=utf-8' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `template_${(turmaAtual?.turma ?? 'turma').replace(/[/\\:*?"<>|]/g, '_')}.csv`
    document.body.appendChild(a)
    a.click()
    document.body.removeChild(a)
    URL.revokeObjectURL(url)
  }

  async function gerarRelatorio() {
    if (!await verificarSessao()) return
    setLoadingRelatorio(true)
    try {
      await exportarRelatorioXlsx()
    } catch (e: unknown) {
      toast.error(extrairErro(e, 'Erro ao gerar relatório.'))
    } finally {
      setLoadingRelatorio(false)
    }
  }

  async function gerarRelatorioTurma() {
    if (!turmaAtual) return
    if (!await verificarSessao()) return
    setLoadingRelatorioTurma(true)
    try {
      await exportarRelatorioTurmaXlsx({
        idTurma: turmaAtual.idTurma,
        idDisciplina: turmaAtual.idDisciplina,
        idEtapa: turmaAtual.idEtapa,
        nomeTurma: turmaAtual.turma,
        nomeDisciplina: turmaAtual.disciplina,
      })
    } catch (e: unknown) {
      toast.error(extrairErro(e, 'Erro ao gerar relatório.'))
    } finally {
      setLoadingRelatorioTurma(false)
    }
  }

  async function confirmarLancamento(dryRun = false) {
    if (!preview) return
    if (preview.id_atividade === null) {
      toast.error('Atividade não encontrada. Crie manualmente no DED+ e tente novamente.')
      return
    }
    setLoading(true)
    if (!await verificarSessao()) { setLoading(false); return }
    try {
      const res = await lancarNotas({ ids: preview.ids, id_atividade: preview.id_atividade, matches, dry_run: dryRun })
      setResultado(res.mensagem)
      setStep('done')
    } catch (e: unknown) {
      const msg = extrairErro(e, 'Erro ao lançar notas.')
      if (is401(e)) { toast.warning(msg); setStep('inicio') } else { toast.error(msg) }
    } finally { setLoading(false) }
  }

  const handleTextoFinal = useCallback((texto: string) => {
    const { registros } = parsearMultiplos(texto)
    if (registros.length === 0) return
    const linhas = registros.map(r => r.linha).join('\n')
    setCsvText(prev => {
      const atual = prev.trimEnd()
      return atual ? `${atual}\n${linhas}` : linhas
    })
  }, [])

  const tempoRestante = tokenStatus?.seconds_remaining ?? 0
  const sessaoAtiva = tokenStatus?.valid ?? false
  const capturando = polling || (captureStatus?.running ?? false)
  const navegadorAberto = captureStatus?.browser_open ?? false
  const turmaAtual = turmas.find(t => t.idTurma === turmaId) ?? turmas[0]

  return (
    <div className="page-container">
      <div className="header">
        <div>
          <h1 className="header-title">DedVoice</h1>
          <p className="header-subtitle">Lançamento de notas no DED+ — SEE/MG</p>
        </div>
        <div className="session-badges">
          {navegadorAberto && (
            <div className="session-badge session-badge--browser">
              <span className="session-badge__label session-badge__label--browser">DED+ aberto</span>
              <button
                className="session-badge__close"
                onClick={async () => { await fecharBrowser(); setCaptureStatus(null) }}
              >fechar</button>
            </div>
          )}
          {sessaoAtiva && (
            <div className="session-badge session-badge--token">
              <span className="session-badge__label session-badge__label--token">Sessão ativa</span>
              <span className={`session-badge__time ${tempoRestante < 300 ? 'session-badge__time--warn' : 'session-badge__time--ok'}`}>
                {formatTempo(tempoRestante)}
              </span>
            </div>
          )}
        </div>
      </div>

      {step === 'inicio' && (
        <Card title="Bem-vindo, Professor!">
          <p className="hint">
            Clique em <strong>Iniciar</strong> para abrir o DED+ e conectar automaticamente.
            {sessaoAtiva && ' Ou continue com a sessão já ativa.'}
          </p>
          {captureStatus && (
            <div className={`status-box ${captureStatus.success ? 'status-box--success' : !captureStatus.running && !captureStatus.success ? 'status-box--error' : 'status-box--running'}`}>
              <span>{captureStatus.running ? '⏳' : captureStatus.success ? '✓' : '✗'}</span>
              {captureStatus.message}
            </div>
          )}
          <div className="btn-group">
            <Btn onClick={conectar} loading={capturando} disabled={capturando}>
              {capturando ? 'Aguardando...' : 'Iniciar'}
            </Btn>
            {sessaoAtiva && (
              <Btn onClick={async () => { const d = await listarTurmas(); setTurmas(d); setTurmaId(d[0]?.idTurma ?? 0); setStep('turma') }} secondary>
                Continuar ({formatTempo(tempoRestante)})
              </Btn>
            )}
          </div>
          <div className="manual-wrapper">
            <button className="manual-toggle" onClick={() => setManualOpen(v => !v)}>
              {manualOpen ? '▲' : '▼'} Inserir token manualmente
            </button>
            {manualOpen && (
              <div className="manual-section">
                <textarea
                  rows={3} placeholder="Bearer eyJ..." value={tokenInput}
                  onChange={e => setTokenInput(e.target.value)} className="field-textarea"
                />
                <Btn onClick={registrarManual} loading={loading} disabled={!tokenInput.trim()}>
                  Registrar
                </Btn>
              </div>
            )}
          </div>
        </Card>
      )}

      {step === 'turma' && (
        <Card title="Selecione a turma e disciplina">
          <select value={turmaId} onChange={e => setTurmaId(Number(e.target.value))} className="field-select">
            {[...turmas].sort((a, b) => a.turma.localeCompare(b.turma, 'pt-BR')).map((t) => <option key={t.idTurma} value={t.idTurma}>{t.turma} — {t.disciplina}</option>)}
          </select>
          <div className="form-row">
            <label className="form-label">
              Avaliação
              <input value={descricao} onChange={e => setDescricao(e.target.value)} className="field-input" />
            </label>
            <label className="form-label form-label--narrow">
              Valor máx.
              <input type="number" value={valor} min={1} max={100} onChange={e => setValor(Number(e.target.value))} className="field-input" />
            </label>
          </div>
          <div className="mt-2">
            <div className="hint-ditar-row">
              <p className="hint">Cole as notas no formato <code>Nome;Nota</code> ou dite "Nome, nota":</p>
              <BotaoDitar onTextoFinal={handleTextoFinal} disabled={loading} />
            </div>
            <textarea rows={10} placeholder={'Ana Julia;7,5\nJoao Pedro;8'} value={csvText} onChange={e => setCsvText(e.target.value)} className="field-textarea" />
          </div>
          {loading && <SkeletonTable />}
          <div className="btn-group">
            <Btn onClick={() => setStep('inicio')} secondary>Voltar</Btn>
            <Btn onClick={buscarAlunos} secondary loading={loading}>Ver alunos</Btn>
            <Btn onClick={gerarRelatorioTurma} secondary loading={loadingRelatorioTurma}>Relatório desta turma</Btn>
            <Btn onClick={gerarRelatorio} secondary loading={loadingRelatorio}>Relatório geral</Btn>
            <Btn onClick={gerarPreview} loading={loading} disabled={!csvText.trim()}>Gerar preview</Btn>
          </div>
        </Card>
      )}

      {step === 'alunos' && (
        <Card title={`Alunos — ${turmaAtual?.turma}`}>
          <p className="hint">{turmaAtual?.disciplina}</p>
          <TabelaAlunos alunos={alunos} />
          <div className="btn-group">
            <Btn onClick={() => setStep('turma')} secondary>Voltar</Btn>
            <Btn onClick={baixarTemplateCsv} secondary>Baixar template</Btn>
          </div>
        </Card>
      )}

      {step === 'preview' && preview && (
        <Card title="Revise o mapeamento">
          <div className="badge-row">
            <Badge variant="success">{preview.n_ok} OK</Badge>
            <Badge variant="warning">{preview.n_incerto} incertos</Badge>
            <Badge variant="danger">{preview.n_nao_realizado} não realizados</Badge>
          </div>
          <p className="hint mt-1">
            Clique em uma nota para editá-la. Desmarque a caixa para não lançar o aluno.
          </p>
          {preview.nomes_sem_match.length > 0 && (
            <div className="status-box status-box--aviso mt-1">
              <strong>{preview.nomes_sem_match.length} nome(s) do professor não associados:</strong>{' '}
              {preview.nomes_sem_match.map(n => `"${n}"`).join(', ')}
            </div>
          )}
          <MatchingTable matches={matches} onChange={setMatches} />
          <div className="btn-group mt-2">
            <Btn onClick={() => setStep('turma')} secondary>Voltar</Btn>
            <Btn onClick={() => confirmarLancamento(true)} secondary loading={loading}>Testar (dry-run)</Btn>
            <Btn onClick={() => confirmarLancamento(false)} loading={loading} danger>Lançar no DED+</Btn>
          </div>
        </Card>
      )}

      {step === 'done' && (
        <Card title="Concluído">
          <p className="result-success">{resultado}</p>
          <p className="hint">Revise os valores no DED+ e clique em <strong>Salvar</strong> manualmente.</p>
          <Btn onClick={() => { setStep('turma'); setPreview(null); setResultado('') }}>Novo lançamento</Btn>
        </Card>
      )}
    </div>
  )
}
