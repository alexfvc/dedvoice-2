import { toast } from 'sonner'
import { useDitado } from '../hooks/useDitado'
import './BotaoDitar.css'

interface Props {
  onTextoFinal: (texto: string) => void
  /** Bloqueia iniciar; não bloqueia parar — gravação em curso deve sempre ter saída. */
  disabled?: boolean
}

export function BotaoDitar({ onTextoFinal, disabled }: Props) {
  const { suportado, ativo, interimText, iniciar, parar } = useDitado(
    onTextoFinal,
    toast.error,
  )

  if (!suportado) {
    return (
      <span className="botao-ditar__nao-suportado">
        Ditado por voz não disponível neste navegador.
      </span>
    )
  }

  return (
    <div className="botao-ditar">
      <button
        type="button"
        className={`botao-ditar__btn${ativo ? ' botao-ditar__btn--gravando' : ''}`}
        onClick={ativo ? parar : iniciar}
        disabled={disabled && !ativo}
        aria-label={ativo ? 'Parar ditado por voz' : 'Iniciar ditado por voz'}
        aria-pressed={ativo}
      >
        <span className="botao-ditar__indicador" aria-hidden="true" />
        {ativo ? 'Parar' : 'Ditar'}
      </button>
      {ativo && interimText && (
        <span className="botao-ditar__interim" aria-live="off">
          {interimText}
        </span>
      )}
    </div>
  )
}
