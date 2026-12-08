from pydantic import BaseModel

from app.core.config import DESCRICAO_PADRAO, VALOR_PADRAO


class TokenEntrada(BaseModel):
    token: str


class TokenStatusSaida(BaseModel):
    valid: bool
    seconds_remaining: int
    expires_at: str | None


class MensagemSaida(BaseModel):
    message: str


class CapturaStatusSaida(BaseModel):
    # Campos em inglês para manter compatibilidade com o frontend existente.
    # Ver docs/padroes-backend.md seção 8 — campos de estado em inglês [Decidido].
    running: bool
    message: str
    success: bool
    browser_open: bool
    token_valid: bool
    seconds_remaining: int


class TurmaSaida(BaseModel):
    turma: str
    disciplina: str
    idTurma: int
    idDisciplina: int
    idEtapa: int
    idPeriodo: int | None = None


class AlunoSaida(BaseModel):
    nomeAluno: str
    idAluno: int | None = None


class NotaItem(BaseModel):
    nome: str
    nota: float


class PreviewEntrada(BaseModel):
    turma: str
    disciplina: str
    notas: list[NotaItem]
    descricao: str = DESCRICAO_PADRAO
    valor: float = VALOR_PADRAO


class ResultadoMatch(BaseModel):
    nome_api: str
    nome_prof: str | None
    nota: float | None
    score: float
    flag: str
    realizado: bool


class PreviewSaida(BaseModel):
    matches: list[ResultadoMatch]
    ids: dict
    id_atividade: int | None
    n_ok: int
    n_incerto: int
    n_nao_realizado: int
    nomes_sem_match: list[str] = []


class LancarEntrada(BaseModel):
    ids: dict
    id_atividade: int
    matches: list[ResultadoMatch]
    dry_run: bool = False


class LancarSaida(BaseModel):
    sucesso: bool
    n_lancados: int
    n_nao_realizados: int
    mensagem: str
