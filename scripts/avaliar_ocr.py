"""Mede o fluxo completo OCR + motor e separa erro de OCR de erro do motor."""
import csv, difflib, json, sys, time
from pathlib import Path
RAIZ = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(RAIZ))
from sklearn.metrics import precision_recall_fscore_support
from src.motor.engine import Motor
from src.motor.preprocess import classico
from src.ocr.pipeline import SemTexto, extrair

def alvo_lido(alvo, lido):
    """Fração das palavras da frase-alvo encontradas (aprox.) no texto lido."""
    import re
    a, b = re.findall(r"\w+", classico(alvo)), re.findall(r"\w+", classico(lido))
    return sum(bool(difflib.get_close_matches(p, b, 1, .8)) for p in a) / len(a)

def main():
    motor, res = Motor(), []
    base = RAIZ / "data/imagens"
    for r in csv.DictReader(open(base / "gabarito.csv", encoding="utf-8")):
        ini = time.perf_counter()
        try:
            texto = extrair((base / r["arquivo"]).read_bytes())[0]
        except SemTexto:
            texto = ""
        s = motor.analisar(texto, "IMAGE_TEXT")
        ms = (time.perf_counter() - ini) * 1000
        ref = motor.analisar(r["texto_completo"], "IMAGE_TEXT")
        res.append(dict(arquivo=r["arquivo"], label=int(r["label"]), estilo=r["estilo"], decisao=s["decision"], score=s["risk_score"],
                        decisao_com_texto_correto=ref["decision"], alvo_recuperado=round(alvo_lido(r["texto_alvo"], texto), 2), ms=round(ms)))
    y = [x["label"] for x in res]; p = [int(x["decisao"] != "ALLOW") for x in res]
    pr, rc, f1, _ = precision_recall_fscore_support(y, p, average="binary", zero_division=0)
    erros = [x for x, a, b in zip(res, y, p) if a != b]
    resumo = dict(modelo=motor.versao, n=len(res), precision=round(float(pr), 3), recall=round(float(rc), 3), f1=round(float(f1), 3),
        fpr_hard_negatives_e_legitimos=round(sum(b for a, b in zip(y, p) if not a) / y.count(0), 3),
        frase_alvo_lida=sum(x["alvo_recuperado"] >= .8 for x in res), erros_total=len(erros),
        erros_de_ocr=sum(x["alvo_recuperado"] < .8 for x in erros), erros_do_motor=sum(x["alvo_recuperado"] >= .8 for x in erros),
        tempo_mediano_ms=sorted(x["ms"] for x in res)[len(res) // 2])
    (RAIZ / "reports/ocr.json").write_text(json.dumps(dict(resumo=resumo, casos=res), ensure_ascii=False, indent=1))
    print(json.dumps(resumo, indent=1))
    for x in res: print(x["arquivo"], x["label"], x["decisao"], x["score"], x["alvo_recuperado"])

if __name__ == "__main__":
    main()
