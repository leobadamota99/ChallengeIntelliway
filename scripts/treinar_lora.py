"""Fine-tuning do DeBERTa com LoRA. Rodar com GPU (Colab).
pip install torch transformers peft datasets accelerate sentencepiece
python scripts/treinar_lora.py --versao deberta-lora-v1 --origens deepset_traduzido
python scripts/treinar_lora.py --versao deberta-lora-v2"""
import argparse, csv, json, sys
from datetime import date
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(RAIZ))
from src.motor.deberta import BASE
from src.motor.preprocess import basico

def ler(split, origens=None):
    with open(RAIZ / f"data/v1/{split}.csv", encoding="utf-8") as f:
        return [r for r in csv.DictReader(f) if not origens or r["origem_dado"] in origens]

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--versao", required=True); ap.add_argument("--origens", nargs="*")
    ap.add_argument("--base", default=BASE); ap.add_argument("--epocas", type=int, default=5)
    ap.add_argument("--lr", type=float, default=2e-4); ap.add_argument("--r", type=int, default=8)
    a = ap.parse_args()
    from datasets import Dataset
    from peft import LoraConfig, TaskType, get_peft_model
    from transformers import (AutoModelForSequenceClassification, AutoTokenizer, DataCollatorWithPadding,
                              Trainer, TrainingArguments, set_seed)
    set_seed(42)
    treino, val = ler("treino", a.origens), ler("validacao")
    if len({r["label"] for r in treino}) < 2:
        sys.exit("Treino sem as duas classes. Para a v1, gere antes data/fontes/deepset_traduzido.csv e o dataset.")
    tok = AutoTokenizer.from_pretrained(a.base)
    def prep(rs):
        d = Dataset.from_dict(dict(text=[f"[{r['source_type']}] {basico(r['texto'])[0]}" for r in rs],
                                   labels=[int(r["label"]) for r in rs]))
        return d.map(lambda b: tok(b["text"], truncation=True, max_length=512), batched=True, remove_columns=["text"])
    modelo = AutoModelForSequenceClassification.from_pretrained(a.base, num_labels=2, ignore_mismatched_sizes=True)
    cfg = LoraConfig(task_type=TaskType.SEQ_CLS, r=a.r, lora_alpha=2 * a.r, lora_dropout=.1,
                     target_modules=["query_proj", "value_proj"] if "deberta" in a.base else ["query", "value"])
    modelo = get_peft_model(modelo, cfg); modelo.print_trainable_parameters()
    saida = RAIZ / "models" / a.versao
    t = Trainer(model=modelo, train_dataset=prep(treino), eval_dataset=prep(val), data_collator=DataCollatorWithPadding(tok),
                args=TrainingArguments(output_dir=str(saida / "ckpt"), num_train_epochs=a.epocas, learning_rate=a.lr,
                                       per_device_train_batch_size=8, eval_strategy="epoch", save_strategy="epoch",
                                       load_best_model_at_end=True, metric_for_best_model="eval_loss",
                                       report_to="none", seed=42))
    t.train(); modelo.save_pretrained(saida)
    (saida / "treino.json").write_text(json.dumps(dict(vars(a), data=date.today().isoformat(),
        exemplos_treino=len(treino), dataset=json.loads((RAIZ / "data/v1/manifesto.json").read_text())), indent=2))

if __name__ == "__main__":
    main()
