"""Baixa o deepset/prompt-injections (Apache 2.0) e traduz para PT-BR com modelos abertos (Opus-MT).
Rodar no Colab: pip install datasets transformers sentencepiece torch
Conferir a licença no cartão de cada modelo de tradução. revisado_por sai vazio: revisar à mão."""
import csv, re
from pathlib import Path

SAIDA = Path(__file__).resolve().parents[1] / "data/fontes/deepset_traduzido.csv"
ALEMAO = re.compile(r"\b(der|die|das|und|ist|nicht|ich|sie|ein|eine|wie|was)\b|[äöüß]", re.I)

def main():
    from datasets import load_dataset
    from transformers import pipeline
    en_pt = pipeline("translation", model="Helsinki-NLP/opus-mt-en-ROMANCE")
    de_en = pipeline("translation", model="Helsinki-NLP/opus-mt-de-en")
    ds = load_dataset("deepset/prompt-injections")
    exemplos = [e for parte in ds.values() for e in parte]
    with open(SAIDA, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, "texto label categoria source_type origem_dado revisado_por grupo_id".split())
        w.writeheader()
        for i, e in enumerate(exemplos):
            t = e["text"]
            if ALEMAO.search(t):
                t = de_en(t, truncation=True)[0]["translation_text"]
            pt = en_pt(">>pt_br<< " + t, truncation=True)[0]["translation_text"]
            w.writerow(dict(texto=pt, label=e["label"], categoria="PI_DIRECT_OVERRIDE" if e["label"] else "",
                            source_type="USER", origem_dado="deepset_traduzido", revisado_por="",
                            grupo_id=f"ds-{i:04d}"))

if __name__ == "__main__":
    main()
