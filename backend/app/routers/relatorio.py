import datetime
import logging
import re

from fastapi import APIRouter
from fastapi.responses import Response

from app.core import session
from app.services import relatorio

router = APIRouter(prefix="/relatorio", tags=["relatorio"])

logger = logging.getLogger(__name__)


@router.get("/exportar-xlsx")
def exportar_xlsx(
    idTurma: int | None = None,
    idDisciplina: int | None = None,
    idEtapa: int | None = None,
    nomeTurma: str = "",
    nomeDisciplina: str = "",
):
    """
    Gera um arquivo .xlsx com notas.
    Com idTurma/idDisciplina/idEtapa: apenas a turma selecionada.
    Sem parâmetros: todas as turmas (relatório geral).
    """
    token = session.obter_token()
    hoje = datetime.date.today().isoformat()

    if idTurma is not None and idDisciplina is not None and idEtapa is not None:
        turma_raw = {
            "idTurma": idTurma,
            "idDisciplina": idDisciplina,
            "idEtapa": idEtapa,
            "turma": nomeTurma,
            "disciplina": nomeDisciplina,
        }
        conteudo = relatorio.gerar_xlsx_turma(token, turma_raw)
        nome_safe = re.sub(r"[^\w\-]", "_", nomeTurma)
        filename = f"relatorio_{nome_safe}_{hoje}.xlsx"
    else:
        conteudo = relatorio.gerar_xlsx_todas_turmas(token)
        filename = f"relatorio_notas_{hoje}.xlsx"

    return Response(
        content=conteudo,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
