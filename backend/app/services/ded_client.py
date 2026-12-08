"""
Cliente HTTP para a API do DED+ (Minas Gerais).
Toda comunicação com dedmais.educacao.mg.gov.br passa por aqui.
"""

import logging
from difflib import SequenceMatcher as SM
from typing import Any

import requests
import urllib3

from app.core.config import BASE_URL, AUTH_BACKEND_URL, PERCENTUAL_APROVACAO
from app.core.erros import DedIndisponivel, EntradaInvalida, NaoEncontrado
from app.utils.aluno import aluno_ativo
from app.utils.jwt import decodificar_payload
from app.utils.texto import norm

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

logger = logging.getLogger(__name__)


# ── Helpers ───────────────────────────────────────────────────────────────────

def _cpf_do_token(token: str) -> str:
    try:
        return decodificar_payload(token)["sub"]
    except Exception:
        logger.warning("Falha ao decodificar payload do token")
        raise EntradaInvalida("Token inválido: não foi possível extrair o CPF.")


def buscar_censo(token: str) -> str:
    try:
        r = requests.get(
            f"{AUTH_BACKEND_URL}/token/user",
            headers=_headers(token),
            verify=False,
            timeout=10,
        )
        r.raise_for_status()
    except requests.RequestException:
        logger.exception("Falha ao buscar censo do usuario")
        raise DedIndisponivel("Falha ao obter dados do usuário no DED+.")
    return r.json()["unidade"]["codigo"]


def _headers(token: str) -> dict:
    return {
        "Authorization":   token,
        "Content-Type":    "application/json",
        "Accept":          "application/json, text/plain, */*",
        "Accept-Language": "pt-BR,pt;q=0.9",
        "Origin":          "https://dedmais.educacao.mg.gov.br",
        "Referer":         "https://dedmais.educacao.mg.gov.br/m1de/",
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/131.0.0.0 Safari/537.36"
        ),
    }


def _get(token: str, path: str, params: dict | None = None) -> Any:  # DED+ retorna JSON sem schema fixo
    try:
        r = requests.get(
            f"{BASE_URL}{path}", headers=_headers(token),
            params=params, verify=False, timeout=30,
        )
        r.raise_for_status()
    except requests.RequestException:
        logger.exception("Falha HTTP em GET %s", path)
        raise DedIndisponivel()
    return r.json()


def _post(token: str, path: str, body: dict) -> Any:  # idem
    try:
        r = requests.post(
            f"{BASE_URL}{path}", headers=_headers(token),
            json=body, verify=False, timeout=30,
        )
        r.raise_for_status()
    except requests.RequestException:
        logger.exception("Falha HTTP em POST %s", path)
        raise DedIndisponivel()
    return r.json()


# ── Descoberta de IDs ─────────────────────────────────────────────────────────

def _sim(a: str, b: str) -> float:
    return SM(None, norm(a), norm(b)).ratio()


def extrair_turma(d: dict) -> str:
    for k in ("turma", "nmTurma", "dcTurma"):
        if d.get(k):
            return d[k]
    return ""


def extrair_disciplina(d: dict) -> str:
    for k in ("nmDisciplina", "disciplina", "dcDisciplina"):
        if d.get(k):
            return d[k]
    return ""


def listar_turmas(token: str) -> list[dict]:
    censo = buscar_censo(token)
    cpf   = _cpf_do_token(token)
    data  = _get(token, f"/disciplina/{censo}/{cpf}")
    return data.get("disciplinasProfessor", [])


def descobrir_ids(token: str, turma_hint: str, disc_hint: str) -> dict:
    discs = listar_turmas(token)

    candidatos = sorted(
        discs,
        key=lambda d: (
            _sim(extrair_turma(d), turma_hint) * 0.5 +
            _sim(extrair_disciplina(d), disc_hint) * 0.5
        ),
        reverse=True,
    )

    best       = candidatos[0]
    id_t       = best.get("idTurma")
    id_d       = best.get("idDisciplina")
    id_e       = best.get("idEtapa")
    id_periodo = best.get("idPeriodo")

    divs = _get(token, "/divisao/atividade", params=dict(
        idDisciplina=id_d, idEtapa=id_e,
        idPeriodo=id_periodo, idTurma=id_t,
    ))

    div_atual = next((d for d in divs if d.get("atual")), None) or (divs[-1] if divs else None)
    if not div_atual:
        raise NaoEncontrado("Nenhuma divisão encontrada para esta turma.")

    return {
        "turma_api":          extrair_turma(best),
        "disciplina_api":     extrair_disciplina(best),
        "idTurma":            id_t,
        "idDisciplina":       id_d,
        "idEtapa":            id_e,
        "idDivisao":          div_atual["id"],
        "dcDivisao":          div_atual.get("dcDivisao", ""),
        "notaMaxima_divisao": div_atual.get("notaMaxima"),
        "idPeriodo":          id_periodo,
    }


# ── Alunos ────────────────────────────────────────────────────────────────────

def listar_alunos_turma(
    token: str,
    idTurma: int,
    idDisciplina: int,
    idEtapa: int,
    idPeriodo: int | None = None,
) -> list[dict]:
    divs = _get(token, "/divisao/atividade", params=dict(
        idDisciplina=idDisciplina, idEtapa=idEtapa,
        idPeriodo=idPeriodo, idTurma=idTurma,
    ))
    div_atual = next((d for d in divs if d.get("atual")), None) or (divs[-1] if divs else None)
    if not div_atual:
        raise NaoEncontrado("Nenhuma divisão encontrada para esta turma.")

    ids = {
        "idDisciplina": idDisciplina,
        "idEtapa": idEtapa,
        "idTurma": idTurma,
        "idDivisao": div_atual["id"],
    }
    alunos = buscar_alunos(token, ids)
    return sorted(
        (a for a in alunos if aluno_ativo(a)),
        key=lambda a: a.get("nomeAluno", ""),
    )


def buscar_relatorio_turma(token: str, idTurma: int, idDisciplina: int, idEtapa: int) -> dict:
    """Relatório completo de uma turma com todas as divisões (sem filtro de divisão)."""
    return _get(token, "/relatorio/geral", params=dict(
        idDisciplina=idDisciplina,
        idEtapa=idEtapa,
        idTurma=idTurma,
    ))


def buscar_alunos(token: str, ids: dict) -> list[dict]:
    rel = _get(token, "/relatorio/geral", params=dict(
        idDisciplina=ids["idDisciplina"],
        idEtapa=ids["idEtapa"],
        idTurma=ids["idTurma"],
        idDivisaoAula=ids["idDivisao"],
        idDivisaoAtividade=ids["idDivisao"],
    ))
    alunos = rel.get("bimestres", [{}])[0].get("listaAluno", rel.get("alunos", []))
    for a in alunos:
        if "nomeAluno" not in a and "nome" in a:
            a["nomeAluno"] = a["nome"]
    return alunos


# ── Atividade ─────────────────────────────────────────────────────────────────

def listar_atividades(token: str, ids: dict) -> list[dict]:
    return _get(token, "/atividade", params=dict(
        idDisciplina=ids["idDisciplina"],
        idEtapa=ids["idEtapa"],
        idTurma=ids["idTurma"],
    ))


def buscar_atividade_completa(token: str, id_atv: int, ids: dict) -> dict:
    atv = _get(token, f"/atividade/{id_atv}", params=dict(
        idTurma=ids["idTurma"],
        tpAvaliacaoAtividade="NORMAL",
        idPeriodo=ids["idPeriodo"],
    ))
    for a in atv.get("listaAluno", []):
        if "nomeAluno" not in a and "nome" in a:
            a["nomeAluno"] = a["nome"]
    return atv


def criar_atividade(token: str, ids: dict, descricao: str, valor: float) -> dict:
    base = {
        "descricao": descricao, "vlNotaMaxima": float(valor),
        "idDivisao": ids["idDivisao"], "dcDivisao": ids["dcDivisao"],
        "tpAvaliacaoAtividade": "NORMAL",
        "percentualAprovacao": PERCENTUAL_APROVACAO,
        "idDisciplina": ids["idDisciplina"],
        "idEtapa": ids["idEtapa"],
        "idTurma": ids["idTurma"],
        "flSimave": False,
    }
    for body in [base, {**base, "divisaoPadrao": False, "idPeriodo": ids["idPeriodo"], "flNotaLancada": False}]:
        try:
            r = requests.put(
                f"{BASE_URL}/atividade", headers=_headers(token),
                json=body, verify=False, timeout=30,
            )
        except requests.RequestException:
            logger.exception("Falha HTTP em PUT /atividade")
            raise DedIndisponivel()
        if r.status_code in (200, 201):
            return r.json()

    logger.warning("Atividade nao criada apos 2 tentativas com PUT /atividade")
    raise DedIndisponivel("Falha ao criar atividade. Crie manualmente no DED+ e passe o id_atividade.")


def buscar_ou_criar_atividade(token: str, ids: dict, descricao: str, valor: float) -> dict:
    for atv in listar_atividades(token, ids):
        if (norm(atv.get("descricao", "")) == norm(descricao)
                and str(atv.get("idDivisao")) == str(ids["idDivisao"])):
            return atv
    return criar_atividade(token, ids, descricao, valor)


# ── Lançamento ────────────────────────────────────────────────────────────────

def lancar_notas(token: str, atv_completo: dict, matches: list[dict], ids: dict) -> dict:
    lista_payload = []
    for m in matches:
        item = dict(m["aluno"])
        if m["realizado"]:
            item["nota"]      = float(m["nota"])
            item["flAusente"] = False
            item["salvar"]    = True
        else:
            item["salvar"] = False
        lista_payload.append(item)

    body = dict(atv_completo)
    body["flNotaLancada"] = True
    body["listaAluno"]    = lista_payload

    _post(token, "/atividade/notas", body)
    _post(token, "/atividade/atualizar/pedencia/cache", {
        "idTurma":      ids["idTurma"],
        "idDisciplina": ids["idDisciplina"],
        "idDivisao":    ids["idDivisao"],
    })

    n_real  = sum(1 for m in matches if m["realizado"])
    n_nao_r = sum(1 for m in matches if not m["realizado"])
    return {"n_lancados": n_real, "n_nao_realizados": n_nao_r}
