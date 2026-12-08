import logging

from fastapi import APIRouter

from app.core import session
from app.models.schemas import AlunoSaida
from app.services import ded_client

router = APIRouter(prefix="/alunos", tags=["alunos"])

logger = logging.getLogger(__name__)


@router.get("", response_model=list[AlunoSaida])
def listar_alunos(
    idTurma: int,
    idDisciplina: int,
    idEtapa: int,
    idPeriodo: int | None = None,
):
    """Lista os alunos ativos de uma turma, ordenados alfabeticamente."""
    token = session.obter_token()
    alunos = ded_client.listar_alunos_turma(
        token, idTurma, idDisciplina, idEtapa, idPeriodo
    )
    return [
        AlunoSaida(
            nomeAluno=a.get("nomeAluno", ""),
            idAluno=a.get("idAluno"),
        )
        for a in alunos
    ]
