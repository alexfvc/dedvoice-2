import base64
import json
import time

import pytest

from app.core import session as sess


def jwt_fake(exp: int | None = None, sub: str = "00000000000") -> str:
    """Gera um JWT de teste sem assinatura real."""
    if exp is None:
        exp = int(time.time()) + 3600
    header = base64.urlsafe_b64encode(b'{"alg":"HS256"}').rstrip(b"=").decode()
    payload = base64.urlsafe_b64encode(
        json.dumps({"exp": exp, "sub": sub}).encode()
    ).rstrip(b"=").decode()
    return f"Bearer {header}.{payload}.assinatura"


@pytest.fixture(autouse=True)
def limpar_sessao():
    """Reseta o estado global da sessão antes e depois de cada teste."""
    with sess._lock:
        sess._token = ""
        sess._expires_at = None
    yield
    with sess._lock:
        sess._token = ""
        sess._expires_at = None
