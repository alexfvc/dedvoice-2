import { useCallback, useEffect, useRef, useState } from 'react'

export interface UseDitadoResult {
  suportado: boolean
  ativo: boolean
  interimText: string
  iniciar: () => void
  parar: () => void
}

function criarReconhecimento(): SpeechRecognition | null {
  const w = window as Window & {
    SpeechRecognition?: typeof SpeechRecognition
    webkitSpeechRecognition?: typeof SpeechRecognition
  }
  const Ctor = w.SpeechRecognition ?? w.webkitSpeechRecognition
  if (!Ctor) return null
  const rec = new Ctor()
  rec.lang = 'pt-BR'
  rec.continuous = true
  rec.interimResults = true
  return rec
}

const ERROS_FATAIS = new Set([
  'audio-capture',
  'network',
  'service-not-allowed',
  'bad-grammar',
  'language-not-supported',
])

/**
 * Hook que encapsula a Web Speech API para ditado contínuo em pt-BR.
 * Chama `onTextoFinal` para cada segmento finalizado pelo reconhecedor.
 * Auto-reinicia ao expirar (~60 s do Chrome) enquanto `ativo` for true.
 */
export function useDitado(
  onTextoFinal: (texto: string) => void,
  onErro?: (mensagem: string) => void,
): UseDitadoResult {
  // Inicializador lazy garante execução única; suporte ao browser não muda durante a sessão
  const [suportado] = useState(() => {
    if (typeof window === 'undefined') return false
    const w = window as unknown as Record<string, unknown>
    return !!(w.SpeechRecognition ?? w.webkitSpeechRecognition)
  })

  const [ativo, setAtivo] = useState(false)
  const [interimText, setInterimText] = useState('')

  const ativoRef = useRef(false)
  const recRef = useRef<SpeechRecognition | null>(null)

  const onTextoFinalRef = useRef(onTextoFinal)
  const onErroRef = useRef(onErro)
  // Speech events são sempre assíncronos — useEffect é suficiente para manter os refs atualizados
  useEffect(() => {
    onTextoFinalRef.current = onTextoFinal
    onErroRef.current = onErro
  }, [onTextoFinal, onErro])

  const _montar = useCallback(() => {
    // Desconecta handlers e para instância anterior para evitar eventos órfãos
    if (recRef.current) {
      recRef.current.onresult = null
      recRef.current.onerror = null
      recRef.current.onend = null
      try { recRef.current.stop() } catch { /* ignora */ }
      recRef.current = null
    }

    const rec = criarReconhecimento()
    if (!rec) return

    rec.onresult = (evt) => {
      let interino = ''
      for (let i = evt.resultIndex; i < evt.results.length; i++) {
        const alternativa = evt.results[i][0].transcript
        if (evt.results[i].isFinal) {
          onTextoFinalRef.current(alternativa.trim())
        } else {
          interino += alternativa
        }
      }
      setInterimText(interino)
    }

    rec.onerror = (evt) => {
      // Ignora eventos assíncronos que chegam após parar() voluntário
      if (!ativoRef.current) return
      if (evt.error === 'no-speech') return

      if (evt.error === 'not-allowed') {
        ativoRef.current = false
        setAtivo(false)
        setInterimText('')
        onErroRef.current?.('Microfone bloqueado. Verifique as permissões do navegador.')
        return
      }

      // Erros fatais: impede que onend tente reiniciar em loop
      if (ERROS_FATAIS.has(evt.error)) {
        ativoRef.current = false
        setAtivo(false)
        setInterimText('')
      }

      onErroRef.current?.(`Erro no reconhecimento de voz: ${evt.error}`)
    }

    rec.onend = () => {
      setInterimText('')
      // Guard de identidade: só reinicia se esta instância ainda for a ativa
      // (evita que onend de instância descartada contamine uma nova sessão)
      if (ativoRef.current && recRef.current === rec) {
        try { rec.start() } catch { /* já iniciado — ignora */ }
      }
    }

    recRef.current = rec
  }, [])

  const iniciar = useCallback(() => {
    if (!suportado || ativoRef.current) return
    _montar()

    // _montar retorna sem criar instância se criarReconhecimento() falhar
    if (!recRef.current) {
      onErroRef.current?.('Reconhecimento de voz não disponível neste navegador.')
      return
    }

    try {
      recRef.current.start()
      ativoRef.current = true
      setAtivo(true)
    } catch {
      onErroRef.current?.('Não foi possível iniciar o microfone.')
    }
  }, [suportado, _montar])

  const parar = useCallback(() => {
    ativoRef.current = false
    setAtivo(false)
    setInterimText('')
    try { recRef.current?.stop() } catch { /* já parado — ignora */ }
    recRef.current = null
  }, [])

  // Limpeza ao desmontar o componente que usa o hook
  useEffect(() => {
    return () => {
      ativoRef.current = false
      try { recRef.current?.stop() } catch { /* ignora */ }
    }
  }, [])

  return { suportado, ativo, interimText, iniciar, parar }
}
