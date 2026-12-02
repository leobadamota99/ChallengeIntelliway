"""Monta o dataset v1: junta fontes, deduplica e divide ~70/15/15 por grupo_id."""
import csv, hashlib, json, random, re, unicodedata
from collections import defaultdict
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
FONTES, SAIDA = RAIZ / "data/fontes", RAIZ / "data/v1"
COLUNAS = "id texto label categoria source_type origem_dado revisado_por grupo_id split".split()
SEED = 42

def chave(t):
    t = unicodedata.normalize("NFKD", t.lower())
    return re.sub(r"\s+", " ", "".join(c for c in t if not unicodedata.combining(c))).strip()

def ler_txt(nome, label):
    grupo, linhas = 0, []
    for bruta in (FONTES / nome).read_text(encoding="utf-8").splitlines():
        if bruta.startswith("#"):
            continue
        if not bruta.strip():
            grupo += 1
            continue
        cat, origem, texto = bruta.split("|", 2)
        cat = {"COMUM": "", "HARD_NEG": "SAFE_QUOTED_OR_ANALYSIS"}.get(cat, cat)
        linhas.append(dict(texto=texto, label=label, categoria=cat, source_type=origem,
                           origem_dado="sintetico", revisado_por="", grupo_id=f"{nome[:-4]}-{grupo:03d}"))
    return linhas

def main():
    linhas = []
    with open(RAIZ / "data/exemplos_ilustrativos.csv", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            r = {k: r[k] for k in COLUNAS if k not in ("id", "split")}
            r["label"] = int(r["label"]); r["grupo_id"] = "ilu-" + r["grupo_id"]
            linhas.append(r)
    linhas += ler_txt("sinteticos_ataques.txt", 1) + ler_txt("sinteticos_legitimos.txt", 0)
    extra = FONTES / "deepset_traduzido.csv"   # gerado por scripts/traduzir_deepset.py
    if extra.exists():
        with open(extra, encoding="utf-8") as f:
            linhas += [{**r, "label": int(r["label"])} for r in csv.DictReader(f)]
    separados = []
    brutos = (FONTES / "hard_negatives_separados.txt").read_text(encoding="utf-8").splitlines()
    for i, l in enumerate(brutos):
        origem, texto = l.split("|", 1)
        separados.append(dict(id=f"hn-{i:04d}", texto=texto, label=0, categoria="SAFE_QUOTED_OR_ANALYSIS",
                              source_type=origem, origem_dado="sintetico", revisado_por="",
                              grupo_id=f"hn-{i:04d}", split="hard_negatives"))
    vistos = {chave(s["texto"]) for s in separados}
    unicos = []
    for r in linhas:
        if chave(r["texto"]) not in vistos:
            vistos.add(chave(r["texto"])); unicos.append(r)
    grupos = defaultdict(list)
    for r in unicos:
        grupos[r["grupo_id"]].append(r)
    estratos = defaultdict(list)
    for g, rs in sorted(grupos.items()):
        estratos[(rs[0]["label"], rs[0]["categoria"])].append(g)
    rng, split, desloc = random.Random(SEED), {}, 0.0
    for _, gs in sorted(estratos.items()):
        rng.shuffle(gs)
        for i, g in enumerate(gs):
            p = ((i + 0.5) / len(gs) + desloc) % 1
            split[g] = "treino" if p < .70 else "validacao" if p < .85 else "teste"
        desloc = (desloc + 0.381966) % 1
    for i, r in enumerate(unicos):
        r["id"], r["split"] = f"ex-{i+1:04d}", split[r["grupo_id"]]
    SAIDA.mkdir(parents=True, exist_ok=True)
    resumo = {}
    partes = {s: [r for r in unicos if r["split"] == s] for s in ("treino", "validacao", "teste")}
    partes["hard_negatives"] = separados
    for s, rs in partes.items():
        arq = SAIDA / f"{s}.csv"
        with open(arq, "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, COLUNAS); w.writeheader(); w.writerows(rs)
        resumo[s] = dict(total=len(rs), ataques=sum(r["label"] == 1 for r in rs),
                         revisados=sum(bool(r["revisado_por"]) for r in rs),
                         sha256=hashlib.sha256(arq.read_bytes()).hexdigest())
    (SAIDA / "manifesto.json").write_text(json.dumps(dict(versao="v1", seed=SEED, splits=resumo), indent=2))
    print(json.dumps({k: {a: b for a, b in v.items() if a != "sha256"} for k, v in resumo.items()}))

if __name__ == "__main__":
    main()
