import axios from 'axios'

export function extrairErro(e: unknown, fallback: string): string {
  if (!axios.isAxiosError(e)) return fallback
  if (e.response?.status === 401) return 'Sessão encerrada. Clique em Iniciar para reconectar.'
  return e.response?.data?.erro?.mensagem ?? fallback
}

export function is401(e: unknown): boolean {
  return axios.isAxiosError(e) && e.response?.status === 401
}
