"""
Matching fuzzy entre nomes do professor e nomes da API do DED+.
"""

import logging
from difflib import SequenceMatcher as SM

logger = logging.getLogger(__name__)

from app.core.config import LIMIAR_OK, LIMIAR_INCERTO
from app.utils.texto import norm


def _sim_norm(na: str, nb: str) -> float:
    r_full = SM(None, na, nb).ratio()

    wa, wb = na.split(), nb.split()
    if not wa or not wb:
        return r_full

    shorter, longer = (wa, wb) if len(wa) <= len(wb) else (wb, wa)
    matched = sum(
        1 for p in shorter
        if any(SM(None, p, q).ratio() >= LIMIAR_INCERTO for q in longer)
    )
    if matched == len(shorter):
        return 1.0
    return max(r_full, matched / len(shorter) * 0.9)


def fazer_matching(alunos_api: list[dict], notas_prof: dict[str, float]) -> list[dict]:
    """
    Matching greedy: cada aluno da API emparelha com o melhor nome disponível do professor.

    Retorna lista de dicts com:
      aluno, nome_api, nome_prof, nota, score, flag, realizado
    """
    norms_prof = {np: norm(np) for np in notas_prof}
    usados: set[str] = set()
    matches = []

    for aluno in alunos_api:
        nome_api = aluno.get("nomeAluno", "")
        norm_api = norm(nome_api)

        melhor_nome  = None
        melhor_score = 0.0
        for np, np_norm in norms_prof.items():
            if np in usados:
                continue
            sc = _sim_norm(np_norm, norm_api)
            if sc > melhor_score:
                melhor_score = sc
                melhor_nome  = np

        if melhor_score >= LIMIAR_INCERTO and melhor_nome:
            usados.add(melhor_nome)
            matches.append({
                "aluno":     aluno,
                "nome_api":  nome_api,
                "nome_prof": melhor_nome,
                "nota":      notas_prof[melhor_nome],
                "score":     melhor_score,
                "flag":      "OK" if melhor_score >= LIMIAR_OK else "~",
                "realizado": True,
            })
        else:
            matches.append({
                "aluno":     aluno,
                "nome_api":  nome_api,
                "nome_prof": None,
                "nota":      None,
                "score":     melhor_score,
                "flag":      "!",
                "realizado": False,
            })

    return matches


def enriquecer_matches(matches_revisados: list, lista_api: list[dict]) -> list[dict]:
    """Reintegra o objeto aluno completo da API em cada match revisado pelo professor."""
    result = []
    for mr in matches_revisados:
        aluno_api = next(
            (a for a in lista_api if a.get("nomeAluno", "") == mr.nome_api),
            {"nomeAluno": mr.nome_api},
        )
        result.append({
            "aluno":     aluno_api,
            "nome_api":  mr.nome_api,
            "nome_prof": mr.nome_prof,
            "nota":      mr.nota,
            "score":     mr.score,
            "flag":      mr.flag,
            "realizado": mr.realizado,
        })
    return result
