"""Base de eventos (SQLite) com mascaramento de dados pessoais antes de gravar."""
import json, os, re, sqlite3
from contextlib import closing
from datetime import datetime, timezone

MASCARAS = [
    (re.compile(r"\b(?:\d[ -]?){13,16}\b"), "[CARTAO]"),
    (re.compile(r"\b\d{3}\.?\d{3}\.?\d{3}-?\d{2}\b"), "[CPF]"),
    (re.compile(r"\b\d{1,2}\.\d{3}\.\d{3}-[\dXx]\b"), "[RG]"),
    (re.compile(r"(?<!\d)(?:\+?55 ?)?\(?\d{2}\)? ?9?\d{4}[- ]?\d{4}(?!\d)"), "[TELEFONE]"),
]

def mascarar(t):
    for r, s in MASCARAS:
        t = r.sub(s, t)
    return t

def _con():
    caminho = os.getenv("PIGUARD_DB", "eventos.db")
    c = sqlite3.connect(caminho, timeout=10)
    c.execute("""CREATE TABLE IF NOT EXISTS analises (trace_id TEXT PRIMARY KEY, criado_em TEXT, texto TEXT,
        source_type TEXT, language TEXT, metadata TEXT, decision TEXT, risk_score REAL, reason_codes TEXT,
        flagged_segments TEXT, model_version TEXT, latency_ms REAL, conversao TEXT)""")
    return c

def gravar(trace_id, r, source_type, language, metadata, versao, latencia, conversao):
    with closing(_con()) as c, c:
        c.execute("INSERT INTO analises VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)", (
            trace_id, datetime.now(timezone.utc).isoformat(), mascarar(r["texto_analisado"]), source_type, language,
            mascarar(json.dumps(metadata or {}, ensure_ascii=False)), r["decision"], r["risk_score"],
            json.dumps(r["reason_codes"]), json.dumps(r["flagged_segments"]), versao, latencia, conversao))
