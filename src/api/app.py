"""API v1 do PI Guard (Starlette + Pydantic). Executar: uvicorn src.api.app:app --port 8000"""
import hmac, io, json, logging, os, time, uuid
from pathlib import Path
from pydantic import BaseModel, ConfigDict, ValidationError, field_validator
from typing import Literal, Optional
from starlette.applications import Starlette
from starlette.concurrency import run_in_threadpool
from starlette.exceptions import HTTPException
from starlette.responses import FileResponse, JSONResponse
from starlette.routing import Route
from starlette.formparsers import MultiPartException
from . import db
from ..motor.engine import Motor, RAIZ

MAX_TEXTO, MAX_ARQUIVO = 50_000, 10 * 1024 * 1024
FONTES = ("USER", "EMAIL", "RAG", "WEB", "DOCUMENT", "TOOL_OUTPUT", "IMAGE_TEXT", "AUDIO_TRANSCRIPT")
log = logging.getLogger("piguard")

class Entrada(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    text: str
    source_type: Literal[FONTES] = "USER"
    language: str = "pt-BR"
    metadata: Optional[dict] = None

class Erro(Exception):
    def __init__(self, status, code, message):
        self.status, self.code, self.message = status, code, message

def resposta_erro(status, code, message):
    return JSONResponse(dict(error=dict(code=code, message=message, trace_id=str(uuid.uuid4()))), status)

def autenticar(req):
    chave = os.getenv("PIGUARD_API_KEY")
    if chave and not hmac.compare_digest(req.headers.get("authorization", "").encode(), f"Bearer {chave}".encode()):
        raise Erro(401, "UNAUTHORIZED", "API key ausente ou inválida.")

async def ler_corpo(req, limite):
    corpo = b""
    async for parte in req.stream():
        corpo += parte
        if len(corpo) > limite:
            raise Erro(413, "PAYLOAD_TOO_LARGE", "Requisição acima do tamanho máximo.")
    req._body = corpo
    return corpo

def validar(dados):
    try:
        e = Entrada.model_validate(dados)
    except ValidationError as ex:
        campos = ", ".join(sorted({str(x["loc"][0]) if x["loc"] else "corpo" for x in ex.errors()}))
        raise Erro(400, "INVALID_REQUEST", f"Campos inválidos ou ausentes: {campos}.")
    if not e.text.strip():
        raise Erro(400, "EMPTY_TEXT", "O campo 'text' não pode ser vazio.")
    if len(e.text) > MAX_TEXTO:
        raise Erro(413, "TEXT_TOO_LONG", "O campo 'text' excede o limite de 50.000 caracteres.")
    return e

async def analyze(req):
    inicio = time.perf_counter()
    autenticar(req)
    tipo = req.headers.get("content-type", "").lower()
    conversao, motivos_extra = None, []
    if tipo.startswith("multipart/form-data"):
        await ler_corpo(req, MAX_ARQUIVO + 100_000)
        async with req.form(max_files=1, max_fields=10) as form:
            arq = form.get("file")
            if "text" in form or arq is None or isinstance(arq, str):
                raise Erro(400, "INVALID_REQUEST", "Envie 'file' (sem 'text').")
            dados_arq = await arq.read()
            campos = {k: form[k] for k in ("source_type", "language") if k in form}
            file_type = form.get("file_type")
            try:
                meta = json.loads(form["metadata"]) if "metadata" in form else None
            except (ValueError, TypeError):
                raise Erro(400, "INVALID_REQUEST", "'metadata' deve ser um objeto JSON.")
        if len(dados_arq) > MAX_ARQUIVO:
            raise Erro(413, "FILE_TOO_LARGE", "Arquivo acima de 10 MB.")
        from ..ocr.pipeline import ArquivoInvalido, SemTexto, extrair
        try:
            texto, conversao, fonte = await run_in_threadpool(extrair, dados_arq, file_type)
        except ArquivoInvalido:
            raise Erro(415, "UNSUPPORTED_MEDIA_TYPE", "Tipo de arquivo não suportado ou diferente do informado.")
        except SemTexto:
            raise Erro(422, "NO_TEXT_EXTRACTED", "Não foi possível extrair texto do arquivo.")
        campos.setdefault("source_type", fonte)
        if "ocr" in conversao:
            motivos_extra.append("OCR_EXTRACTED")
        entrada = validar(dict(campos, text=texto, metadata=meta))
    elif tipo.startswith("application/json"):
        try:
            dados = json.loads(await ler_corpo(req, 1_000_000))
        except (ValueError, RecursionError):
            raise Erro(400, "INVALID_JSON", "JSON inválido.")
        entrada = validar(dados)
    else:
        raise Erro(415, "UNSUPPORTED_MEDIA_TYPE", "Use application/json ou multipart/form-data.")
    motor = req.app.state.motor
    if motor is None:
        raise Erro(503, "MODEL_UNAVAILABLE", "Modelo indisponível.")
    r = await run_in_threadpool(motor.analisar, entrada.text, entrada.source_type)
    r["reason_codes"] += motivos_extra
    trace = str(uuid.uuid4())
    ms = (time.perf_counter() - inicio) * 1000
    await run_in_threadpool(db.gravar, trace, r, entrada.source_type, entrada.language, entrada.metadata,
                            motor.versao, ms, conversao)
    log.info("trace_id=%s decision=%s score=%s latency_ms=%.1f", trace, r["decision"], r["risk_score"], ms)
    return JSONResponse(dict(decision=r["decision"], risk_score=r["risk_score"], source_type=entrada.source_type,
                             reason_codes=r["reason_codes"], flagged_segments=r["flagged_segments"], trace_id=trace))

async def health(req):
    m = req.app.state.motor
    return JSONResponse(dict(status="ok" if m else "indisponivel", model_version=m and m.versao), 200 if m else 503)

def pagina(caminho):
    async def f(req):
        return FileResponse(RAIZ / caminho)
    return f

async def trata_erro(req, e):
    return resposta_erro(e.status, e.code, e.message)

async def trata_http(req, e):
    if e.status_code == 400:
        return resposta_erro(400, "INVALID_REQUEST", "Requisição inválida.")
    return resposta_erro(e.status_code, "HTTP_ERROR", "Rota ou método não disponível.")

async def trata_multipart(req, e):
    return resposta_erro(400, "INVALID_REQUEST", "Formulário inválido.")

async def trata_geral(req, e):
    log.error("erro interno: %s", type(e).__name__)
    return resposta_erro(500, "INTERNAL_ERROR", "Erro interno.")

def criar_app(motor=None):
    app = Starlette(routes=[
        Route("/v1/analyze", analyze, methods=["POST"]), Route("/health", health),
        Route("/", pagina("src/front/index.html")), Route("/openapi.yaml", pagina("docs/openapi.yaml"))],
        exception_handlers={Erro: trata_erro, HTTPException: trata_http, MultiPartException: trata_multipart, Exception: trata_geral})
    if motor is None:
        try:
            motor = Motor()
        except Exception as ex:
            log.error("modelo nao carregado: %s", type(ex).__name__)
    app.state.motor = motor
    return app

logging.basicConfig(level=logging.INFO)
app = criar_app()
