import pytest

from app.services.matching import enriquecer_matches, fazer_matching
from app.models.schemas import ResultadoMatch


def _alunos(*nomes: str) -> list[dict]:
    return [{"nomeAluno": n} for n in nomes]


def _notas(**kwargs: float) -> dict[str, float]:
    return dict(kwargs)


# ── fazer_matching ────────────────────────────────────────────────────────────

def test_match_exato_retorna_flag_ok():
    alunos = _alunos("MARIA SILVA")
    notas = _notas(**{"MARIA SILVA": 8.0})
    resultado = fazer_matching(alunos, notas)
    assert len(resultado) == 1
    assert resultado[0]["flag"] == "OK"
    assert resultado[0]["nota"] == 8.0
    assert resultado[0]["realizado"] is True


def test_match_com_acento_retorna_flag_ok():
    alunos = _alunos("JOÃO SOUZA")
    notas = _notas(**{"João Souza": 7.5})
    resultado = fazer_matching(alunos, notas)
    assert resultado[0]["flag"] in ("OK", "~")
    assert resultado[0]["realizado"] is True


def test_aluno_sem_par_recebe_nao_realizado():
    alunos = _alunos("ANA PEREIRA")
    notas = _notas(**{"OUTRO NOME": 5.0})
    resultado = fazer_matching(alunos, notas)
    assert resultado[0]["flag"] == "!"
    assert resultado[0]["realizado"] is False
    assert resultado[0]["nota"] is None


def test_lista_alunos_vazia_retorna_vazio():
    assert fazer_matching([], {"ALGUEM": 6.0}) == []


def test_notas_vazio_marca_todos_como_nao_realizado():
    alunos = _alunos("CARLOS LIMA", "ANA SOUZA")
    resultado = fazer_matching(alunos, {})
    assert all(m["flag"] == "!" for m in resultado)
    assert all(not m["realizado"] for m in resultado)


def test_matching_greedy_nao_reutiliza_nome_do_professor():
    """Dois alunos com nomes parecidos não devem ganhar a mesma nota do professor."""
    alunos = _alunos("PEDRO ALVES", "PEDRO ALVES JUNIOR")
    notas = _notas(**{"PEDRO ALVES": 9.0})
    resultado = fazer_matching(alunos, notas)
    realizados = [m for m in resultado if m["realizado"]]
    assert len(realizados) == 1


def test_match_multiplos_alunos_associa_corretamente():
    alunos = _alunos("MARIA SILVA", "JOSE SANTOS")
    notas = _notas(**{"MARIA SILVA": 8.0, "JOSE SANTOS": 6.5})
    resultado = fazer_matching(alunos, notas)
    por_api = {m["nome_api"]: m for m in resultado}
    assert por_api["MARIA SILVA"]["nota"] == 8.0
    assert por_api["JOSE SANTOS"]["nota"] == 6.5


# ── enriquecer_matches ────────────────────────────────────────────────────────

def _resultado_match(nome_api: str, realizado: bool = True) -> ResultadoMatch:
    return ResultadoMatch(
        nome_api=nome_api,
        nome_prof="QUALQUER" if realizado else None,
        nota=7.0 if realizado else None,
        score=0.95 if realizado else 0.0,
        flag="OK" if realizado else "!",
        realizado=realizado,
    )


def test_enriquecer_preenche_aluno_quando_encontrado():
    match = _resultado_match("MARIA SILVA")
    lista_api = [{"nomeAluno": "MARIA SILVA", "idAluno": 42}]
    resultado = enriquecer_matches([match], lista_api)
    assert resultado[0]["aluno"]["idAluno"] == 42


def test_enriquecer_cria_stub_quando_aluno_nao_encontrado():
    match = _resultado_match("DESCONHECIDO")
    resultado = enriquecer_matches([match], [])
    assert resultado[0]["aluno"] == {"nomeAluno": "DESCONHECIDO"}


def test_enriquecer_lista_vazia_retorna_vazio():
    assert enriquecer_matches([], []) == []
