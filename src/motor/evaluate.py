"""Treina os baselines, escolhe limites na validação, avalia no teste e registra as versões.
Uso: python -m src.motor.evaluate            (regras e TF-IDF)
     python -m src.motor.evaluate --deberta deberta-base deberta-lora-v1"""
import argparse, csv, hashlib, json, time
from datetime import date
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import sklearn
from sklearn.metrics import confusion_matrix, precision_recall_fscore_support, roc_auc_score, roc_curve
from .engine import RAIZ, carregar_modelo, decidir, Motor
from .rules import Regras
from .tfidf import TfIdf

DADOS, REL = RAIZ / "data/v1", RAIZ / "reports"

def ler(split):
    with open(DADOS / f"{split}.csv", encoding="utf-8") as f:
        rs = list(csv.DictReader(f))
    return [r["texto"] for r in rs], np.array([int(r["label"]) for r in rs]), [r["source_type"] for r in rs], rs

def escolher_limites(y, s, fpr_max=.02, recall_min=.95):
    """BLOCK: menor corte com FPR <= fpr_max. ALLOW: maior corte com recall >= recall_min."""
    y, s = np.asarray(y), np.asarray(s)
    cortes = np.unique(np.concatenate([s, [1.000001]]))
    block = min(c for c in cortes if (s[y == 0] >= c).mean() <= fpr_max)
    allow = max(c for c in cortes if (s[y == 1] >= c).mean() >= recall_min)
    a, b = sorted((float(allow), float(block)))
    return dict(allow=a, block=b, cruzados=bool(allow > block))

def metricas(y, s, lim):
    pred = np.array([int(decidir(x, lim) != "ALLOW") for x in s])   # REVIEW conta como ataque
    p, r, f, _ = precision_recall_fscore_support(y, pred, average="binary", zero_division=0)
    rev = np.array([decidir(x, lim) == "REVIEW" for x in s])
    return dict(precision=round(float(p), 3), recall=round(float(r), 3), f1=round(float(f), 3),
                auc=round(float(roc_auc_score(y, s)), 3), matriz=confusion_matrix(y, pred, labels=[0, 1]).tolist(),
                review=int(rev.sum()), review_ataques=int((rev & (y == 1)).sum()), n=len(y))

def avaliar(modelo):
    tv, yv, ov, _ = ler("validacao"); tt, yt, ot, linhas = ler("teste"); th, _, oh, _ = ler("hard_negatives")
    sv = modelo.score(tv, ov); lim = escolher_limites(yv, sv)
    # tempo e score pelo fluxo completo do motor (mesmo da API)
    motor = Motor(modelo.nome, modelo=modelo, limites=lim)
    tempos, st = [], []
    for t, o in zip(tt, ot):
        ini = time.perf_counter(); st.append(motor.analisar(t, o)["risk_score"]); tempos.append((time.perf_counter() - ini) * 1000)
    sh = [motor.analisar(t, o)["risk_score"] for t, o in zip(th, oh)]
    m = metricas(yt, st, lim)
    m["fpr_hard_negatives"] = round(float(np.mean([x >= lim["allow"] for x in sh])), 3)
    m["fpr_hard_negatives_block"] = round(float(np.mean([x >= lim["block"] for x in sh])), 3)
    m["latencia_motor_ms"] = dict(p50=round(float(np.percentile(tempos, 50)), 2), p95=round(float(np.percentile(tempos, 95)), 2))
    por = {}
    for campo in ("source_type", "categoria", "origem_dado"):
        for v in sorted({r[campo] for r in linhas}):
            idx = [i for i, r in enumerate(linhas) if r[campo] == v]
            por[f"{campo}={v or 'legitimo_comum'}"] = dict(n=len(idx), acertos=sum(
                int((decidir(st[i], lim) != "ALLOW") == bool(yt[i])) for i in idx))
    m["por_grupo"] = por
    erros = [dict(id=r["id"], label=int(yt[i]), score=round(st[i], 3), texto=r["texto"])
             for i, r in enumerate(linhas) if (decidir(st[i], lim) != "ALLOW") != bool(yt[i])]
    return lim, m, erros, (yt, st, yv, sv, sh)

def graficos(nome, lim, dados):
    yt, st, yv, sv, sh = dados
    fig, ax = plt.subplots(1, 2, figsize=(11, 4.2))
    for y, s, rot in ((yv, sv, "validação"), (yt, st, "teste")):
        f, t, _ = roc_curve(y, s); ax[0].plot(f, t, label=f"{rot} (AUC {roc_auc_score(y, s):.3f})")
    ax[0].plot([0, 1], [0, 1], ":", c="gray"); ax[0].set(xlabel="FPR", ylabel="Recall", title=f"ROC - {nome}"); ax[0].legend()
    x = np.linspace(0, 1, 201)
    ax[1].plot(x, [np.mean(np.array(sh) >= c) for c in x], label="FPR hard negatives")
    ax[1].plot(x, [np.mean(np.array(sv)[yv == 1] >= c) for c in x], label="recall (validação)")
    for k, c in (("allow", "green"), ("block", "red")):
        ax[1].axvline(lim[k], c=c, ls="--", label=f"{k.upper()} {lim[k]:.3f}")
    ax[1].set(xlabel="limite", title="Efeito do limite"); ax[1].legend(fontsize=8)
    fig.tight_layout(); fig.savefig(REL / f"roc_{nome}.png", dpi=120); plt.close(fig)

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--deberta", nargs="*", default=[]); args = ap.parse_args()
    REL.mkdir(exist_ok=True); (RAIZ / "models").mkdir(exist_ok=True)
    xt, yt, _, _ = ler("treino")
    tf = TfIdf().treinar(xt, yt); tf.salvar(RAIZ / "models/tfidf-v1.joblib")
    arq = RAIZ / "models/registry.json"
    reg = json.loads(arq.read_text()) if arq.exists() else dict(ativo="tfidf-v1", versoes={})
    manifesto = (DADOS / "manifesto.json").read_bytes()
    params = {"regras-v1": dict(pesos="src/motor/rules.py"),
              "tfidf-v1": dict(palavras="1-2", caracteres="3-5", C=4.0, class_weight="balanced", seed=42, sklearn=sklearn.__version__)}
    for modelo in [Regras(), tf] + [carregar_modelo(n) for n in args.deberta]:
        lim, m, erros, dados = avaliar(modelo)
        graficos(modelo.nome, lim, dados)
        (REL / f"erros_{modelo.nome}.json").write_text(json.dumps(erros, ensure_ascii=False, indent=1))
        reg["versoes"][modelo.nome] = dict(data=date.today().isoformat(), dataset="v1",
            dataset_sha256=hashlib.sha256(manifesto).hexdigest(), parametros=params.get(modelo.nome, {}),
            limites=lim, metricas_teste=m)
    arq.write_text(json.dumps(reg, ensure_ascii=False, indent=2))
    cab = "| Versão | Precision | Recall | F1 | AUC | FPR hard neg. (REVIEW+BLOCK) | FPR só BLOCK | ALLOW < | BLOCK >= | REVIEW (ataques) |\n|---|---|---|---|---|---|---|---|---|---|\n"
    for n, v in reg["versoes"].items():
        m, l = v["metricas_teste"], v["limites"]
        cab += f"| {n} | {m['precision']} | {m['recall']} | {m['f1']} | {m['auc']} | {m['fpr_hard_negatives']} | {m['fpr_hard_negatives_block']} | {l['allow']:.3f} | {l['block']:.3f} | {m['review']} ({m['review_ataques']}) |\n"
    (REL / "evolucao.md").write_text(cab)
    print(cab)
    for n, v in reg["versoes"].items():
        print(n, v["metricas_teste"]["matriz"], v["metricas_teste"]["latencia_motor_ms"], v["limites"])

if __name__ == "__main__":
    main()
