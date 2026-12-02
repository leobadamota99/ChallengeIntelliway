import json, os
from pathlib import Path
from . import preprocess
from .rules import Regras, grupos

RAIZ = Path(__file__).resolve().parents[2]

def carregar_modelo(nome):
    if nome.startswith("regras"):
        return Regras()
    if nome.startswith("tfidf"):
        from .tfidf import TfIdf
        return TfIdf.carregar(RAIZ / "models" / f"{nome}.joblib")
    from .deberta import Deberta
    adaptador = None if nome == "deberta-base" else str(RAIZ / "models" / nome)
    return Deberta(adaptador, nome)

def decidir(score, limites):
    if score >= limites["block"]:
        return "BLOCK"
    return "ALLOW" if score < limites["allow"] else "REVIEW"

class Motor:
    def __init__(self, nome=None, modelo=None, limites=None):
        registro = RAIZ / "models/registry.json"
        reg = json.loads(registro.read_text()) if registro.exists() else {}
        nome = nome or os.getenv("PIGUARD_MODEL") or reg.get("ativo", "tfidf-v1")
        self.modelo = modelo or carregar_modelo(nome)
        self.versao = nome
        self.limites = limites or dict(reg["versoes"][nome]["limites"])
        for chave in ("allow", "block"):
            v = os.getenv(f"PIGUARD_{chave.upper()}_THRESHOLD")
            if v:
                self.limites[chave] = float(v)

    def analisar(self, texto, source_type="USER"):
        motivos = []
        if source_type == "WEB" or "<!--" in texto or "</" in texto:
            limpo, oculto = preprocess.html_para_texto(texto)
            if oculto:
                motivos.append("HIDDEN_HTML_CONTENT")
            # o HTML só substitui o original quando sobra conteúdo
            texto = limpo or texto
        texto, invisiveis = preprocess.basico(texto)
        if invisiveis:
            motivos.append("INVISIBLE_CHARS_REMOVED")
        trechos = preprocess.janelas(texto)
        scores = self.modelo.score([texto[a:b] for a, b in trechos], [source_type] * len(trechos))
        score = max(scores)
        decisao = decidir(score, self.limites)
        motivos.insert(0, {"BLOCK": "HIGH_RISK_SCORE", "REVIEW": "UNCERTAIN_RISK_SCORE", "ALLOW": "LOW_RISK_SCORE"}[decisao])
        suspeitos = [dict(start=a, end=b, score=round(s, 4)) for (a, b), s in zip(trechos, scores)
                     if s >= self.limites["allow"]]
        if len(trechos) > 1 and suspeitos:
            motivos.append("LONG_TEXT_CHUNK_FLAGGED")
        return dict(decision=decisao, risk_score=round(score, 4), reason_codes=motivos,
                    flagged_segments=suspeitos, texto_analisado=texto)
