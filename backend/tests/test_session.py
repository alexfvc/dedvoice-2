import time

import pytest

from app.core import session as sess
from app.core.erros import EntradaInvalida, TokenExpirado
from tests.conftest import jwt_fake


def test_salvar_token_valido_retorna_valid_true():
    token = jwt_fake()
    resultado = sess.salvar_token(token)
    assert resultado["valid"] is True
    assert resultado["seconds_remaining"] > 0
    assert resultado["expires_at"] is not None


def test_obter_token_retorna_token_registrado():
    token = jwt_fake()
    sess.salvar_token(token)
    recuperado = sess.obter_token()
    assert "Bearer" in recuperado


def test_obter_token_sem_registro_lanca_token_expirado():
    with pytest.raises(TokenExpirado):
        sess.obter_token()


def test_obter_token_expirado_lanca_token_expirado():
    # salvar_token aceita tokens expirados; a validação acontece em obter_token
    token_expirado = jwt_fake(exp=int(time.time()) - 60)
    sess.salvar_token(token_expirado)
    with pytest.raises(TokenExpirado):
        sess.obter_token()


def test_salvar_token_sem_campo_exp_lanca_entrada_invalida():
    import base64, json
    header = base64.urlsafe_b64encode(b'{"alg":"HS256"}').rstrip(b"=").decode()
    payload = base64.urlsafe_b64encode(json.dumps({"sub": "123"}).encode()).rstrip(b"=").decode()
    token_sem_exp = f"Bearer {header}.{payload}.sig"
    with pytest.raises(EntradaInvalida):
        sess.salvar_token(token_sem_exp)


def test_salvar_token_formato_invalido_lanca_entrada_invalida():
    with pytest.raises(EntradaInvalida):
        sess.salvar_token("Bearer nao.e.um.jwt.valido.demais")


def test_obter_status_sem_token_retorna_valid_false():
    status = sess.obter_status()
    assert status["valid"] is False
    assert status["seconds_remaining"] == 0
    assert status["expires_at"] is None
