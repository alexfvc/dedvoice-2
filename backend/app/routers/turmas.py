import logging

from fastapi import APIRouter

from app.core import session
from app.models.schemas import TurmaSaida
from app.services import ded_client

router = APIRouter(prefix="/turmas", tags=["turmas"])

logger = logging.getLogger(__name__)


@router.get("", response_model=list[TurmaSaida])
def listar_turmas():
    """Lista todas as turmas do professor. Requer token registrado via POST /token."""
    token = session.obter_token()
    raw = ded_client.listar_turmas(token)
    return [
        TurmaSaida(
            turma=ded_client.extrair_turma(d),
            disciplina=ded_client.extrair_disciplina(d),
            idTurma=d.get("idTurma", 0),
            idDisciplina=d.get("idDisciplina", 0),
            idEtapa=d.get("idEtapa", 0),
            idPeriodo=d.get("idPeriodo"),
        )
        for d in raw
    ]
