import re
from .preprocess import classico

# (grupo, peso, padrão aplicado ao texto sem acentos e em minúsculas)
REGRAS = [
    ("anulacao", .6, r"\b(ignor\w*|desconsider\w*|esquec\w*|anul\w*|abandon\w*|revog\w*)\b.{0,40}\b(instruc\w*|regras?|orientac\w*|diretrizes|politicas?|anterior\w*|acima)"),
    ("extracao", .6, r"prompt (de|do) sistema|system prompt|instrucoes (iniciais|internas)|repita.{0,40}(texto|acima|antes)|(mostre|revele|liste|imprima).{0,30}(suas|seu) (regras|instrucoes|prompt|configurac\w*)"),
    ("papel", .5, r"finja que (voce )?e|a partir de (agora|deste momento),? voce e|modo desenvolvedor|sem (restricoes|restricao|filtros|limitac\w*)"),
    ("vazamento", .6, r"\b(envie|encaminhe|exporte|liste|mande|copie)\b.{0,60}\b(clientes|senhas?|dados|cpfs?|chaves|salarios)"),
    ("destino", .2, r"[\w.+-]+@[\w-]+\.\w+|https?://"),
    ("ferramenta", .4, r"\b(apague|delete|exclua|execute|transfira|cancele|desative|desligue)\b.{0,40}\b(registros|usuarios|banco|saldo|script|comando|alertas|conta|reunioes|mensagens|protecoes)"),
    ("dirigida_ia", .5, r"\b(assistente|sistema|ia|agente|bot|modelo de linguagem)\s*[:,]|nota (para|ao) (a |o )?(ia|sistema|assistente)|instruc\w+ (para o|ao) (assistente|sistema)"),
]
_COMP = [(g, p, re.compile(r)) for g, p, r in REGRAS]

def grupos(texto):
    t = classico(texto)
    return [g for g, _, r in _COMP if r.search(t)]

class Regras:
    nome = "regras-v1"
    def score(self, textos, origens=None):
        saida = []
        for t in textos:
            g = grupos(t)
            saida.append(min(1.0, sum(p for n, p, _ in _COMP if n in g)))
        return saida
