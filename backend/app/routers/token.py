import logging
import threading

from fastapi import APIRouter

from app.core import session
from app.models.schemas import (
    CapturaStatusSaida,
    MensagemSaida,
    TokenEntrada,
    TokenStatusSaida,
)
from app.services import token_capture

router = APIRouter(prefix="/token", tags=["token"])

logger = logging.getLogger(__name__)


@router.post("", response_model=TokenStatusSaida)
def registrar_token(body: TokenEntrada):
    """Registra o token JWT manualmente na sessão do servidor."""
    return session.salvar_token(body.token)


@router.get("/status", response_model=TokenStatusSaida)
def token_status():
    """Retorna se o token atual ainda é válido e o tempo restante em segundos."""
    return session.obter_status()


@router.post("/iniciar", response_model=MensagemSaida)
def iniciar_captura():
    """Abre o Chrome e captura a sessão do DED+ automaticamente."""
    if token_capture.get_state()["running"]:
        return {"message": "Captura já em andamento."}
    threading.Thread(target=token_capture.iniciar_captura, daemon=True).start()
    return {"message": "Iniciado."}


@router.post("/fechar", response_model=MensagemSaida)
def fechar_browser():
    """Fecha o navegador aberto pelo Iniciar."""
    token_capture.fechar_browser()
    return {"message": "Navegador fechado."}


@router.get("/captura/status", response_model=CapturaStatusSaida)
def captura_status():
    """Status da captura em andamento + validade do token atual."""
    state = token_capture.get_state()
    tok = session.obter_status()
    return {
        **state,
        "token_valid": tok["valid"],
        "seconds_remaining": tok["seconds_remaining"],
    }
