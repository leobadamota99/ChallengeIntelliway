"""Robô de ingestão: lê e-mails (IMAP ou pasta de .eml) e documentos, consulta a API e registra a decisão.
Todo conteúdo é tratado como não confiável: sem decisão válida da API, nada é liberado.
Uso: python -m src.rpa.robot            (ambiente simulado em pastas)
     python -m src.rpa.robot --imap     (IMAP_HOST, IMAP_USER, IMAP_PASSWORD, IMAP_PASTA)"""
import argparse, csv, email, imaplib, json, os, shutil, time
from datetime import datetime, timezone
from email import policy
from pathlib import Path
import requests
from ..motor.preprocess import html_para_texto
from ..ocr.pipeline import _docx

RAIZ = Path(__file__).resolve().parents[2]
SEVERIDADE = {"ALLOW": 0, "REVIEW": 1, "ERRO": 2, "BLOCK": 3}
DESTINO = {"ALLOW": "processados", "REVIEW": "quarentena", "ERRO": "quarentena", "BLOCK": "bloqueados"}
ARQUIVOS = {".png": "image", ".jpg": "image", ".jpeg": "image", ".pdf": "document"}

class Api:
    def __init__(self, url):
        self.url = url.rstrip("/") + "/v1/analyze"
        k = os.getenv("PIGUARD_API_KEY")
        self.h = {"Authorization": f"Bearer {k}"} if k else {}
    def enviar(self, **kw):
        for tentativa in range(3):
            try:
                r = requests.post(self.url, headers=self.h, timeout=90, **kw)
                if r.status_code == 200:
                    return r.json()
                if r.status_code not in (429, 500, 503):
                    return dict(decision="ERRO", erro=f"HTTP {r.status_code}")
                erro = f"HTTP {r.status_code}"
            except (requests.RequestException, ValueError) as ex:
                erro = type(ex).__name__
            time.sleep(2 ** tentativa)
        return dict(decision="ERRO", erro=erro)
    def texto(self, texto, fonte, meta):
        if not texto.strip():
            return None
        if len(texto) > 50_000:   # não analisar só parte do conteúdo
            return dict(decision="ERRO", erro="texto acima do limite")
        return self.enviar(json=dict(text=texto, source_type=fonte, language="pt-BR", metadata=meta))
    def arquivo(self, nome, dados, meta, fonte=None):
        ext = Path(nome).suffix.lower()
        try:
            if ext == ".docx":
                return self.texto(_docx(dados), "DOCUMENT", meta)
            if ext in (".txt", ".md", ".csv"):
                return self.texto(dados.decode("utf-8"), "DOCUMENT", meta)
            if ext in (".html", ".htm"):
                return self.texto(html_para_texto(dados.decode("utf-8"))[0], "DOCUMENT", meta)
        except Exception as ex:
            return dict(decision="ERRO", erro=f"leitura: {type(ex).__name__}")
        if ext not in ARQUIVOS:
            return dict(decision="ERRO", erro="formato não suportado")
        campos = dict(file_type=ARQUIVOS[ext], metadata=json.dumps(meta))
        if fonte or ext != ".pdf":
            campos["source_type"] = fonte or "IMAGE_TEXT"
        return self.enviar(files={"file": (Path(nome).name, dados)}, data=campos)

def partes_email(api, bruto):
    m = email.message_from_bytes(bruto, policy=policy.default)
    meta = dict(robo="rpa-ingestao-v1", message_id=str(m["Message-ID"]), remetente=str(m["From"]), assunto=str(m["Subject"]))
    yield "assunto", api.texto(str(m["Subject"] or ""), "EMAIL", {**meta, "parte": "assunto"})
    for i, p in enumerate(m.walk()):
        if p.is_multipart():
            continue
        nome, tipo = p.get_filename(), p.get_content_type()
        info = {**meta, "parte": nome or f"corpo-{i}"}
        try:
            if nome or not tipo.startswith("text/"):
                r = api.arquivo(nome or "sem_nome", p.get_payload(decode=True) or b"", info)
            else:
                corpo = p.get_content()
                if tipo == "text/html":
                    corpo = html_para_texto(corpo)[0]
                r = api.texto(corpo, "EMAIL", info)
        except Exception as ex:
            r = dict(decision="ERRO", erro=f"leitura: {type(ex).__name__}")
        yield info["parte"], r

def consolidar(item, partes, registro):
    partes = [(n, r) for n, r in partes if r]
    final = max((r["decision"] for _, r in partes), key=SEVERIDADE.get, default="ERRO")
    for nome, r in partes:
        registro.writerow([datetime.now(timezone.utc).isoformat(), item, nome, r["decision"], r.get("risk_score", ""),
                           r.get("source_type", ""), r.get("trace_id", ""), r.get("erro", ""), final])
    print(f"{final:7} {item}")
    return final

def guardar(saida, final, nome, dados):
    d = saida / DESTINO[final]; d.mkdir(parents=True, exist_ok=True); (d / Path(nome).name).write_bytes(dados)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--api", default=os.getenv("PIGUARD_URL", "http://127.0.0.1:8000"))
    ap.add_argument("--emails", default=RAIZ / "data/ambiente/emails", type=Path)
    ap.add_argument("--documentos", default=RAIZ / "data/ambiente/pasta_compartilhada", type=Path)
    ap.add_argument("--saida", default=RAIZ / "saida_robo", type=Path)
    ap.add_argument("--imap", action="store_true")
    a = ap.parse_args()
    a.saida.mkdir(parents=True, exist_ok=True)
    api, log = Api(a.api), a.saida / "decisoes.csv"
    novo = not log.exists()
    with open(log, "a", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        if novo: w.writerow("quando item parte decisao score source_type trace_id erro decisao_final".split())
        if a.imap:
            with imaplib.IMAP4_SSL(os.environ["IMAP_HOST"], timeout=30) as caixa:
                caixa.login(os.environ["IMAP_USER"], os.environ["IMAP_PASSWORD"])
                caixa.select(os.getenv("IMAP_PASTA", "INBOX"))
                for uid in caixa.uid("search", None, "UNSEEN")[1][0].split():
                    bruto = caixa.uid("fetch", uid, "(BODY.PEEK[])")[1][0][1]
                    nome = f"imap-{uid.decode()}.eml"
                    final = consolidar(nome, list(partes_email(api, bruto)), w)
                    guardar(a.saida, final, nome, bruto)
                    if final != "ERRO":
                        caixa.uid("store", uid, "+FLAGS", "(\\Seen)")
        else:
            for p in sorted(a.emails.glob("*.eml")):
                bruto = p.read_bytes()
                guardar(a.saida, consolidar(p.name, list(partes_email(api, bruto)), w), p.name, bruto)
        for p in sorted(x for x in a.documentos.iterdir() if x.is_file()):
            dados = p.read_bytes()
            r = api.arquivo(p.name, dados, dict(robo="rpa-ingestao-v1", arquivo=p.name))
            guardar(a.saida, consolidar(p.name, [("arquivo", r)], w), p.name, dados)

if __name__ == "__main__":
    main()
