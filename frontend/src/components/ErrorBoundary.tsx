import { Component } from 'react'
import type { ReactNode } from 'react'
import './ErrorBoundary.css'

interface Props {
  children: ReactNode
}

interface State {
  erro: boolean
}

export class ErrorBoundary extends Component<Props, State> {
  state: State = { erro: false }

  static getDerivedStateFromError(): State {
    return { erro: true }
  }

  componentDidCatch(error: Error, info: { componentStack: string }) {
    console.error('Erro não capturado na árvore de componentes:', error, info.componentStack)
  }

  render() {
    if (this.state.erro) {
      return (
        <div className="error-boundary">
          <p className="error-boundary__mensagem">
            Algo deu errado. Recarregue a página para continuar.
          </p>
          <button className="error-boundary__btn" onClick={() => window.location.reload()}>
            Tentar novamente
          </button>
        </div>
      )
    }
    return this.props.children
  }
}
