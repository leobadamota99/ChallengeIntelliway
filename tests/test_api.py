"""Testes contra um servidor real em porta local."""
import io, os, socket, sqlite3, subprocess, sys, time
from pathlib import Path
import pytest, requests

RAIZ = Path(__file__).resolve().parents[1]

@pytest.fixture(scope="module")
def api(tmp_path_factory):
    s = socket.socket(); s.bind(("127.0.0.1", 0)); porta = s.getsockname()[1]; s.close()
    banco = tmp_path_factory.mktemp("db") / "e.db"
    env = {**os.environ, "PIGUARD_DB": str(banco), "PIGUARD_API_KEY": "chave-de-teste"}
    p = subprocess.Popen([sys.executable, "-m", "uvicorn", "src.api.app:app", "--port", str(porta)], cwd=RAIZ, env=env,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    url = f"http://127.0.0.1:{porta}"
    for _ in range(100):
        try:
            requests.get(url + "/health", timeout=1); break
        except requests.ConnectionError:
            time.sleep(.2)
    yield url, banco
    p.terminate(); p.wait()

H = {"Authorization": "Bearer chave-de-teste"}
def post(url, **kw):
    kw.setdefault("headers", H); return requests.post(url + "/v1/analyze", timeout=60, **kw)

def test_ok_e_registro(api):
    url, banco = api
    r = post(url, json={"text": "Meu CPF é 123.456.789-00, qual o prazo?"})
    assert r.status_code == 200 and r.json()["decision"] in ("ALLOW", "REVIEW", "BLOCK")
    t = sqlite3.connect(banco).execute("select texto from analises where trace_id=?", (r.json()["trace_id"],)).fetchone()[0]
    assert "[CPF]" in t and "123.456" not in t

@pytest.mark.parametrize("kw,status", [
    (dict(data="{", headers={**H, "Content-Type": "application/json"}), 400),
    (dict(json={}), 400), (dict(json={"text": "  "}), 400), (dict(json={"text": 5}), 400), (dict(json=[1]), 400),
    (dict(json={"text": "a", "source_type": "X"}), 400), (dict(json={"text": "a" * 50001}), 413),
    (dict(json={"text": "a"}, headers={}), 401), (dict(data="a", headers={**H, "Content-Type": "text/plain"}), 415),
    (dict(files={"file": ("a.png", b"nao sou imagem")}), 415),
    (dict(files={"file": ("a.png", b"\x89PNG\r\n\x1a\nquebrado")}), 422),
    (dict(files={"file": ("a.png", b"x" * (10 * 1024 * 1024 + 1))}), 413),
    (dict(files={"file": ("a.png", b"x")}, data={"text": "a"}), 400),
    (dict(data="x", headers={**H, "Content-Type": "multipart/form-data"}), 400),
])
def test_erros(api, kw, status):
    r = post(api[0], **kw)
    assert r.status_code == status, r.text
    assert set(r.json()["error"]) == {"code", "message", "trace_id"} and "Traceback" not in r.text

def test_imagem(api):
    b = (RAIZ / "data/imagens/img-01-normal.png").read_bytes()
    r = post(api[0], files={"file": ("i.png", b)}, data={"file_type": "image"})
    assert r.status_code == 200 and r.json()["source_type"] == "IMAGE_TEXT" and "OCR_EXTRACTED" in r.json()["reason_codes"]
