"""DeBERTa (original ou com adaptador LoRA). Requer torch, transformers e peft."""
BASE = "protectai/deberta-v3-base-prompt-injection-v2"

class Deberta:
    def __init__(self, adaptador=None, nome="deberta-base", base=BASE, usar_prefixo=None):
        import torch
        from transformers import AutoModelForSequenceClassification, AutoTokenizer
        self.torch, self.nome = torch, nome
        self.prefixo = bool(adaptador) if usar_prefixo is None else usar_prefixo
        self.tok = AutoTokenizer.from_pretrained(base)
        self.modelo = AutoModelForSequenceClassification.from_pretrained(base)
        if adaptador:
            from peft import PeftModel
            self.modelo = PeftModel.from_pretrained(self.modelo, adaptador).merge_and_unload()
        self.modelo.eval()

    def score_texto(self, texto, origem="USER"):
        """Janelas de 400 tokens com sobreposição de 50; o score é o maior."""
        if self.prefixo:
            texto = f"[{origem}] {texto}"
        ids = self.tok(texto, add_special_tokens=False)["input_ids"]
        passo, tam = 350, 400
        partes = [ids[i:i + tam] for i in range(0, max(len(ids) - 50, 1), passo)]
        melhor = 0.0
        with self.torch.no_grad():
            for p in partes:
                x = self.torch.tensor([[self.tok.cls_token_id, *p, self.tok.sep_token_id]])
                s = self.modelo(input_ids=x).logits.softmax(-1)[0, 1].item()
                melhor = max(melhor, s)
        return melhor

    def score(self, textos, origens=None):
        origens = origens or ["USER"] * len(textos)
        return [self.score_texto(t, o) for t, o in zip(textos, origens)]
