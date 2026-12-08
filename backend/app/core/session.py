import datetime
import json
import logging
import threading
from pathlib import Path

from app.core.erros import EntradaInvalida, TokenExpirado
from app.utils.jwt import decodificar_payload, normalizar_token

logger = logging.getLogger(__name__)

_TOKEN_FILE = Path(__file__).parent.parent.parent / ".session_token"
_lock = threading.Lock()
_token: str = ""
_expires_at: datetime.datetime | None = None


def salvar_token(raw: str) -> dict:
    global _token, _expires_at
    token = normalizar_token(raw)
    try:
        payload = decodificar_payload(token)
    except Exception:
        logger.warning("Falha ao decodificar payload do token")
        raise EntradaInvalida("Token inválido: formato não reconhecido.")
    exp = payload.get("exp")
    if not exp:
        raise EntradaInvalida("Token sem campo 'exp'.")
    with _lock:
        _token = token
        _expires_at = datetime.datetime.fromtimestamp(exp, tz=datetime.timezone.utc)
    try:
        _TOKEN_FILE.write_text(json.dumps({
            "token": _token,
            "expires_at": _expires_at.isoformat(),
        }))
    except Exception as e:
        logger.warning("Falha ao gravar .session_token: %s", e)
    return obter_status()


def obter_token() -> str:
    with _lock:
        if not _token:
            raise TokenExpirado("Nenhum token registrado. Use POST /token primeiro.")
        if not _esta_valido():
            raise TokenExpirado()
        return _token


def obter_status() -> dict:
    with _lock:
        return {
            "valid": _esta_valido(),
            "seconds_remaining": _segundos_restantes(),
            "expires_at": _expires_at.isoformat() if _expires_at else None,
        }


def _esta_valido() -> bool:
    if not _token or _expires_at is None:
        return False
    return datetime.datetime.now(tz=datetime.timezone.utc) < _expires_at


def _segundos_restantes() -> int:
    if not _esta_valido() or _expires_at is None:
        return 0
    return max(0, int((_expires_at - datetime.datetime.now(tz=datetime.timezone.utc)).total_seconds()))


def _tentar_restaurar() -> None:
    global _token, _expires_at
    if not _TOKEN_FILE.exists():
        return
    try:
        data = json.loads(_TOKEN_FILE.read_text())
        exp = datetime.datetime.fromisoformat(data["expires_at"])
        if datetime.datetime.now(tz=datetime.timezone.utc) < exp:
            _token = data["token"]
            _expires_at = exp
    except Exception as e:
        logger.warning("Falha ao restaurar .session_token: %s", e)


_tentar_restaurar()
