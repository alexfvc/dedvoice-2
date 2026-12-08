# turmaOrigem=True + dataRemanejamento preenchido = aluno saiu desta turma por remanejamento.
def aluno_ativo(aluno: dict) -> bool:
    saiu_por_remanejamento = (
        bool(aluno.get("dataRemanejamento", ""))
        and aluno.get("turmaOrigem", False)
    )
    return (
        not aluno.get("dispensado", False)
        and not aluno.get("dataEncerramento", "")
        and not saiu_por_remanejamento
    )
