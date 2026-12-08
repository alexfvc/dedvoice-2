import logging

# Configurar antes de qualquer import que possa logar na inicialização (ex.: session._tentar_restaurar).
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)-8s %(name)s - %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)

logger = logging.getLogger(__name__)

from fastapi import FastAPI, HTTPException, Request  # noqa: E402
from fastapi.exception_handlers import http_exception_handler  # noqa: E402
from fastapi.exceptions import RequestValidationError  # noqa: E402
from fastapi.middleware.cors import CORSMiddleware  # noqa: E402
from fastapi.responses import JSONResponse  # noqa: E402

from app.core.erros import ErroDominio  # noqa: E402
from app.routers import alunos, turmas, notas, token, relatorio  # noqa: E402

app = FastAPI(
    title="DedVoice API",
    description="Backend para lançamento de notas no DED+ (SEE/MG)",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://localhost:3000",
        "https://server-alexfvc.alewife-climb.ts.net",
    ],
    allow_origin_regex=r"chrome-extension://.*",
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(ErroDominio)
def handler_dominio(request: Request, exc: ErroDominio) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_http,
        content={"erro": {"codigo": exc.codigo, "mensagem": exc.mensagem}},
    )


@app.exception_handler(RequestValidationError)
def handler_validacao(request: Request, exc: RequestValidationError) -> JSONResponse:
    return JSONResponse(
        status_code=422,
        content={"erro": {"codigo": "entrada_invalida", "mensagem": "Dados de entrada inválidos."}},
    )


@app.exception_handler(HTTPException)
async def handler_http(request: Request, exc: HTTPException):
    # Delega ao handler padrão do FastAPI para manter o comportamento de 404/405.
    return await http_exception_handler(request, exc)


@app.exception_handler(Exception)
def handler_generico(request: Request, exc: Exception) -> JSONResponse:
    logger.exception("Erro não tratado em %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=500,
        content={"erro": {"codigo": "erro_interno", "mensagem": "Erro interno do servidor."}},
    )


app.include_router(token.router)
app.include_router(turmas.router)
app.include_router(notas.router)
app.include_router(alunos.router)
app.include_router(relatorio.router)


@app.get("/health")
def health():
    return {"status": "ok"}
