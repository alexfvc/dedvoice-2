"""Exceções de domínio do DedVoice. Nunca importar FastAPI aqui."""


class ErroDominio(Exception):
    codigo: str = "erro_interno"
    mensagem: str = "Erro interno do servidor."
    status_http: int = 500

    def __init__(self, mensagem: str | None = None) -> None:
        if mensagem is not None:
            self.mensagem = mensagem
        super().__init__(self.mensagem)


class TokenExpirado(ErroDominio):
    codigo = "token_expirado"
    mensagem = "O token do DED+ expirou. Registre um novo via POST /token."
    status_http = 401


class EntradaInvalida(ErroDominio):
    codigo = "entrada_invalida"
    mensagem = "Dados de entrada inválidos."
    status_http = 422


class NaoEncontrado(ErroDominio):
    codigo = "nao_encontrado"
    mensagem = "Recurso não encontrado."
    status_http = 404


class DedIndisponivel(ErroDominio):
    codigo = "ded_indisponivel"
    mensagem = "Falha de comunicação com o DED+."
    status_http = 502
