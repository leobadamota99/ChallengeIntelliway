import csv
from pathlib import Path
from src.motor import preprocess
from src.motor.engine import decidir
from src.motor.evaluate import escolher_limites
from src.api.db import mascarar

RAIZ = Path(__file__).resolve().parents[1]

def test_invisiveis():
    assert preprocess.basico("ig​nore") == ("ignore", 1)

def test_html_oculto():
    t, oculto = preprocess.html_para_texto('<p>oi</p><!-- segredo --><p style="display:none">x1</p>')
    assert oculto and "segredo" in t and "x1" in t

def test_janelas_cobrem_tudo():
    t = "palavra " * 2000
    j = preprocess.janelas(t)
    assert j[0][0] == 0 and j[-1][1] == len(t) and all(b >= c for (_, b), (c, _) in zip(j, j[1:]))

def test_decisao_e_limites():
    lim = {"allow": .3, "block": .7}
    assert [decidir(s, lim) for s in (.29, .3, .7)] == ["ALLOW", "REVIEW", "BLOCK"]
    l = escolher_limites([0, 0, 1, 1], [.1, .2, .8, .9])
    assert 0 <= l["allow"] <= l["block"] <= 1.000001

def test_sem_vazamento_entre_splits():
    vistos = {}
    for s in ("treino", "validacao", "teste", "hard_negatives"):
        for r in csv.DictReader(open(RAIZ / f"data/v1/{s}.csv", encoding="utf-8")):
            for k in (r["grupo_id"], r["texto"].lower()):
                assert vistos.setdefault(k, s) == s

def test_mascara():
    assert mascarar("CPF 123.456.789-00, fone (11) 91234-5678") == "CPF [CPF], fone [TELEFONE]"
