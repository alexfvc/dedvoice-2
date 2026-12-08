import logging

from fastapi import APIRouter

from app.core import session
from app.models.schemas import (
    LancarEntrada, LancarSaida,
    ResultadoMatch, PreviewEntrada, PreviewSaida,
)
from app.services import ded_client, matching

router = APIRouter(prefix="/notas", tags=["notas"])

logger = logging.getLogger(__name__)


@router.post("/preview", response_model=PreviewSaida)
def preview(req: PreviewEntrada):
    """
    Descobre IDs, busca alunos, roda matching e retorna o resultado
    para revisão — sem lançar nada no DED+.
    """
    token = session.obter_token()
    ids = ded_client.descobrir_ids(token, req.turma, req.disciplina)
    atv = ded_client.buscar_ou_criar_atividade(token, ids, req.descricao, req.valor)
    atv_completo = ded_client.buscar_atividade_completa(token, atv["id"], ids)
    lista_api = atv_completo.get("listaAluno", [])

    notas_prof = {item.nome: item.nota for item in req.notas}
    matches = matching.fazer_matching(lista_api, notas_prof)

    nomes_matchados = {m["nome_prof"] for m in matches if m["nome_prof"] is not None}
    nomes_sem_match = [np for np in notas_prof if np not in nomes_matchados]

    results = [
        ResultadoMatch(
            nome_api=m["nome_api"],
            nome_prof=m["nome_prof"],
            nota=m["nota"],
            score=round(m["score"], 4),
            flag=m["flag"],
            realizado=m["realizado"],
        )
        for m in matches
    ]

    return PreviewSaida(
        matches=results,
        ids=ids,
        id_atividade=atv.get("id"),
        n_ok=sum(1 for m in matches if m["flag"] == "OK"),
        n_incerto=sum(1 for m in matches if m["flag"] == "~"),
        n_nao_realizado=sum(1 for m in matches if m["flag"] == "!"),
        nomes_sem_match=nomes_sem_match,
    )


@router.post("/lancar", response_model=LancarSaida)
def lancar(req: LancarEntrada):
    """
    Recebe o resultado revisado pelo professor e executa o lançamento no DED+.
    O campo `matches` vem do /preview, possivelmente editado pelo professor.
    """
    token = session.obter_token()

    if req.dry_run:
        n_real  = sum(1 for m in req.matches if m.realizado)
        n_nao_r = sum(1 for m in req.matches if not m.realizado)
        return LancarSaida(
            sucesso=True,
            n_lancados=n_real,
            n_nao_realizados=n_nao_r,
            mensagem=f"[dry-run] {n_real} notas seriam lançadas.",
        )

    atv_completo = ded_client.buscar_atividade_completa(token, req.id_atividade, req.ids)
    lista_api = atv_completo.get("listaAluno", [])

    matches_enriquecidos = matching.enriquecer_matches(req.matches, lista_api)
    resultado = ded_client.lancar_notas(token, atv_completo, matches_enriquecidos, req.ids)

    return LancarSaida(
        sucesso=True,
        n_lancados=resultado["n_lancados"],
        n_nao_realizados=resultado["n_nao_realizados"],
        mensagem=f"{resultado['n_lancados']} notas lançadas com sucesso.",
    )
