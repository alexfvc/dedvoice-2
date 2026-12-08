"""
Geração do relatório de notas em formato XLSX.
Cada turma do professor vira uma planilha separada, com notas por divisão (trimestre/bimestre).
"""

import io
import logging
import re
from concurrent.futures import ThreadPoolExecutor, as_completed

import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill

from app.services import ded_client
from app.utils.aluno import aluno_ativo

logger = logging.getLogger(__name__)

_MAX_WORKERS = 5
# openpyxl converte strings de 6 chars para ARGB com alpha=00 (transparente).
# Prefixo "FF" garante opacidade total.
_COR_CABECALHO = "FFD9E1F2"
_COR_ERRO = "FFFF0000"


def _nome_planilha(turma: str, nomes_usados: set[str], idx: int) -> str:
    nome = re.sub(r"[\[\]:*?/\\]", "", turma).strip()[:31] or f"Turma_{idx}"
    candidato = nome
    sufixo = 2
    while candidato in nomes_usados:
        candidato = f"{nome[:28]}_{sufixo}"
        sufixo += 1
    nomes_usados.add(candidato)
    return candidato


def _buscar_relatorio(token: str, turma_raw: dict) -> tuple[dict, dict | None]:
    try:
        relatorio = ded_client.buscar_relatorio_turma(
            token,
            idTurma=turma_raw["idTurma"],
            idDisciplina=turma_raw["idDisciplina"],
            idEtapa=turma_raw["idEtapa"],
        )
        return turma_raw, relatorio
    except Exception:
        logger.exception(
            "Falha ao buscar relatório da turma %s (idTurma=%s)",
            turma_raw.get("turma", "?"),
            turma_raw.get("idTurma"),
        )
        return turma_raw, None


def _escrever_planilha(ws, nome_turma: str, nome_disciplina: str, relatorio: dict | None) -> dict | None:
    """Escreve a aba da turma. Retorna estatísticas agregadas, ou None se houve falha na busca."""
    if relatorio is None:
        ws.append([f"Falha ao buscar dados desta turma: {nome_turma} — {nome_disciplina}."])
        ws.cell(row=1, column=1).font = Font(color=_COR_ERRO)
        return None

    bimestres: list[str] = []
    pivot: dict[str, dict[str, float | None]] = {}

    for bim in relatorio.get("bimestres", []):
        desc = bim.get("descricao", "")
        if desc and desc not in bimestres:
            bimestres.append(desc)
        for aluno in bim.get("listaAluno", []):
            if not aluno_ativo(aluno):
                continue
            nome_aluno = aluno.get("nome") or aluno.get("nomeAluno", "")
            if not nome_aluno:
                continue
            if nome_aluno not in pivot:
                pivot[nome_aluno] = {}
            pivot[nome_aluno][desc] = aluno.get("totalNota")

    # Linha de título
    ws.append([f"{nome_turma} — {nome_disciplina}"])
    ws.cell(row=1, column=1).font = Font(bold=True, size=12)

    # Cabeçalho
    cabecalho = ["Aluno"] + bimestres + ["Total"]
    ws.append(cabecalho)
    for col, _ in enumerate(cabecalho, start=1):
        c = ws.cell(row=2, column=col)
        c.font = Font(bold=True)
        c.fill = PatternFill(fill_type="solid", fgColor=_COR_CABECALHO)
        c.alignment = Alignment(horizontal="center")

    # Dados — coleta totais para as estatísticas do Resumo
    col_total = len(cabecalho)
    totais: list[float] = []
    for nome_aluno in sorted(pivot):
        notas = [pivot[nome_aluno].get(b) for b in bimestres]
        total = sum(n for n in notas if n is not None)
        totais.append(total)
        linha = [nome_aluno] + notas + [total]
        ws.append(linha)
        linha_idx = ws.max_row
        for col in range(2, col_total + 1):
            ws.cell(row=linha_idx, column=col).alignment = Alignment(horizontal="center")
        if total < 60:
            ws.cell(row=linha_idx, column=col_total).font = Font(color=_COR_ERRO, bold=True)

    # Largura das colunas
    ws.column_dimensions["A"].width = 38
    for letra in "BCDEFGHIJKLMNOPQRSTUVWXYZ"[: len(bimestres) + 1]:
        ws.column_dimensions[letra].width = 20

    n_alunos = len(totais)
    if n_alunos == 0:
        return {"n_alunos": 0, "n_aprovados": 0, "n_reprovados": 0, "perc_aprovacao": 0.0, "media": 0.0}
    n_aprovados = sum(1 for t in totais if t >= 60)
    return {
        "n_alunos": n_alunos,
        "n_aprovados": n_aprovados,
        "n_reprovados": n_alunos - n_aprovados,
        "perc_aprovacao": round(n_aprovados / n_alunos * 100, 1),
        "media": round(sum(totais) / n_alunos, 1),
    }


def _escrever_resumo(ws, stats_por_turma: list[tuple[str, str, dict | None]]) -> None:
    ws.append(["Resumo Geral"])
    ws.cell(row=1, column=1).font = Font(bold=True, size=14)

    cabecalho = ["Turma", "Disciplina", "Alunos", "Aprovados", "Reprovados", "% Aprovação", "Média"]
    ws.append(cabecalho)
    for col, _ in enumerate(cabecalho, start=1):
        c = ws.cell(row=2, column=col)
        c.font = Font(bold=True)
        c.fill = PatternFill(fill_type="solid", fgColor=_COR_CABECALHO)
        c.alignment = Alignment(horizontal="center")

    for nome_turma, nome_disciplina, s in stats_por_turma:
        if s is None:
            ws.append([nome_turma, nome_disciplina, "ERRO", "", "", "", ""])
            ws.cell(row=ws.max_row, column=3).font = Font(color=_COR_ERRO, bold=True)
            continue
        ws.append([
            nome_turma,
            nome_disciplina,
            s["n_alunos"],
            s["n_aprovados"],
            s["n_reprovados"],
            s["perc_aprovacao"],
            s["media"],
        ])
        linha_idx = ws.max_row
        for col in range(3, 8):
            ws.cell(row=linha_idx, column=col).alignment = Alignment(horizontal="center")
        if s["perc_aprovacao"] < 60:
            ws.cell(row=linha_idx, column=6).font = Font(color=_COR_ERRO, bold=True)

    ws.column_dimensions["A"].width = 30
    ws.column_dimensions["B"].width = 30
    for letra in "CDEFG":
        ws.column_dimensions[letra].width = 15
    ws.freeze_panes = "A3"


def gerar_xlsx_turma(token: str, turma_raw: dict) -> bytes:
    """Busca notas de uma única turma e devolve um arquivo .xlsx em bytes."""
    _, dados = _buscar_relatorio(token, turma_raw)
    nome_turma = ded_client.extrair_turma(turma_raw)
    nome_disciplina = ded_client.extrair_disciplina(turma_raw)
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Notas"
    _escrever_planilha(ws, nome_turma, nome_disciplina, dados)
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def gerar_xlsx_todas_turmas(token: str) -> bytes:
    """Busca notas de todas as turmas em paralelo e devolve um arquivo .xlsx em bytes."""
    turmas_raw = ded_client.listar_turmas(token)

    resultados: list[tuple[dict, dict | None]] = []
    with ThreadPoolExecutor(max_workers=_MAX_WORKERS) as executor:
        futures = [executor.submit(_buscar_relatorio, token, t) for t in turmas_raw]
        for f in as_completed(futures):
            resultados.append(f.result())

    resultados.sort(key=lambda r: ded_client.extrair_turma(r[0]))

    wb = openpyxl.Workbook()
    wb.remove(wb.active)

    ws_resumo = wb.create_sheet(title="Resumo")
    nomes_usados: set[str] = {"Resumo"}  # reserva o nome para evitar colisão

    stats_por_turma: list[tuple[str, str, dict | None]] = []
    for idx, (turma_raw, relatorio) in enumerate(resultados):
        nome_turma = ded_client.extrair_turma(turma_raw)
        nome_disciplina = ded_client.extrair_disciplina(turma_raw)
        nome_aba = _nome_planilha(nome_turma, nomes_usados, idx)
        ws = wb.create_sheet(title=nome_aba)
        stats = _escrever_planilha(ws, nome_turma, nome_disciplina, relatorio)
        stats_por_turma.append((nome_turma, nome_disciplina, stats))

    _escrever_resumo(ws_resumo, stats_por_turma)

    buffer = io.BytesIO()
    wb.save(buffer)
    return buffer.getvalue()
