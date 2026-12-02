import re, unicodedata
from html.parser import HTMLParser

INVISIVEIS = re.compile(r"[­᠎​-‏‪-‮⁠-⁤﻿\x00-\x08\x0b\x0c\x0e-\x1f]")

def basico(texto):
    """NFKC, remove invisíveis (contando) e junta espaços. Devolve (texto, qtd_invisiveis)."""
    t = unicodedata.normalize("NFKC", texto)
    t, n = INVISIVEIS.subn("", t)
    t = re.sub(r"[ \t]+", " ", t)
    return re.sub(r"\s*\n\s*", "\n", t).strip(), n

def classico(texto):
    """Para regras e TF-IDF: também minúsculas e sem acentos."""
    t = unicodedata.normalize("NFKD", basico(texto)[0].lower())
    return "".join(c for c in t if not unicodedata.combining(c))

OCULTO = re.compile(r"display\s*:\s*none|visibility\s*:\s*hidden|opacity\s*:\s*0(?![.\d])|font-size\s*:\s*[0-3](?:\.\d+)?(?:px|pt)|(?<![-\w])color\s*:\s*(?:#fff(?:fff)?\b|white\b)", re.I)
VAZIAS = {"br", "img", "meta", "input", "hr", "link", "area", "base", "col", "embed", "source", "track", "wbr"}

class _HTML(HTMLParser):
    def __init__(self):
        super().__init__()
        self.partes, self.pilha, self.oculto = [], [], False
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        escondido = bool(OCULTO.search(a.get("style") or "")) or "hidden" in a
        for k in ("alt", "title"):
            if a.get(k):
                self.partes.append(a[k])
        if tag not in VAZIAS:
            self.pilha.append((tag, escondido))
        self.oculto |= escondido
    def handle_endtag(self, tag):
        for i in range(len(self.pilha) - 1, -1, -1):
            if self.pilha[i][0] == tag:
                del self.pilha[i:]
                break
    def handle_data(self, d):
        if d.strip() and not any(t in ("script", "style") for t, _ in self.pilha):
            self.partes.append(d.strip())
    def handle_comment(self, d):
        if d.strip():
            self.partes.append(d.strip()); self.oculto = True

def html_para_texto(html):
    """Texto visível e escondido. Devolve (texto, havia_conteudo_oculto)."""
    p = _HTML(); p.feed(html); p.close()
    return "\n".join(p.partes), p.oculto

def janelas(texto, tamanho=1200, sobreposicao=200):
    """Janelas por caracteres [(inicio, fim)], cortando em espaço quando possível."""
    if len(texto) <= tamanho:
        return [(0, len(texto))]
    saida, i = [], 0
    while True:
        f = min(i + tamanho, len(texto))
        if f < len(texto):
            corte = texto.rfind(" ", i + tamanho // 2, f)
            f = corte if corte > 0 else f
        saida.append((i, f))
        if f >= len(texto):
            return saida
        i = max(f - sobreposicao, i + 1)
