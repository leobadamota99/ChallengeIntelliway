"""Conversão de arquivo em texto: imagem e PDF digitalizado (OCR), PDF com texto, DOCX, HTML e TXT."""
import io, zipfile
import cv2, numpy as np, pypdfium2 as pdfium, pytesseract
from PIL import Image
from ..motor.preprocess import html_para_texto

MAX_PIXELS, MAX_PAGINAS = 25_000_000, 10

class ArquivoInvalido(Exception): pass
class SemTexto(Exception): pass

def tipo_real(b):
    if b.startswith(b"\x89PNG\r\n\x1a\n") or b.startswith(b"\xff\xd8\xff"): return "image"
    if b.startswith(b"%PDF"): return "pdf"
    ini = b[:500].lstrip().lower()
    if ini.startswith((b"<!doctype html", b"<html")): return "html"
    return None

def preprocessar(img):
    """Variantes: cinza ampliado + binarização Otsu, e CLAHE (realça baixo contraste)."""
    g = cv2.cvtColor(np.array(img.convert("RGB")), cv2.COLOR_RGB2GRAY)
    if max(g.shape) < 2500:
        g = cv2.resize(g, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
    otsu = cv2.threshold(g, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)[1]
    realce = cv2.createCLAHE(clipLimit=4.0, tileGridSize=(8, 8)).apply(g)
    # diferença para o fundo local: texto quase da cor do fundo vira preto
    fundo = cv2.medianBlur(g, 31)
    local = np.where(cv2.absdiff(g, fundo) > 6, 0, 255).astype(np.uint8)
    return [otsu, realce, local]

def ocr_imagem(img):
    if img.width * img.height > MAX_PIXELS:
        raise ArquivoInvalido("imagem grande demais")
    linhas, vistas = [], set()
    for v in preprocessar(img):
        for l in pytesseract.image_to_string(v, lang="por", timeout=30).splitlines():
            k = "".join(c for c in l.lower() if c.isalnum())
            if len(k) >= 3 and k not in vistas:
                vistas.add(k); linhas.append(l.strip())
    return "\n".join(linhas)

def _pdf(b):
    doc = pdfium.PdfDocument(b)
    textos, usou_ocr = [], False
    for i in range(min(len(doc), MAX_PAGINAS)):
        pag = doc[i]
        direto = pag.get_textpage().get_text_range().strip()
        tem_imagem = any(o.type == 3 for o in pag.get_objects())
        if direto:
            textos.append(direto)
        if not direto or tem_imagem:
            usou_ocr = True
            textos.append(ocr_imagem(pag.render(scale=200 / 72).to_pil()))
    if len(doc) > MAX_PAGINAS:   # não analisar só parte do documento
        raise ArquivoInvalido("paginas demais")
    return "\n".join(textos), "ocr" if usou_ocr else "pdf_texto"

def _docx(b):
    from docx import Document
    with zipfile.ZipFile(io.BytesIO(b)) as z:
        if sum(i.file_size for i in z.infolist()) > 50_000_000:
            raise ArquivoInvalido("docx grande demais")
    d = Document(io.BytesIO(b))
    # lê todos os nós de texto do XML, inclusive tabelas, caixas de texto, cabeçalhos e rodapés
    raizes = [d.element] + [p._element for s in d.sections for p in (s.header, s.footer)]
    linhas = []
    for r in raizes:
        for p in r.iter("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}p"):
            linhas.append("".join(t.text or "" for t in p.iter("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}t")))
    return "\n".join(l for l in linhas if l.strip())

def extrair(b, file_type=None):
    """Devolve (texto, conversao, source_type padrão)."""
    real = tipo_real(b)
    if real is None or (file_type and file_type not in {"image": ("image",), "pdf": ("document", "pdf"), "html": ("document", "html")}[real]):
        raise ArquivoInvalido("tipo")
    try:
        if real == "image":
            texto, conv, fonte = ocr_imagem(Image.open(io.BytesIO(b))), "ocr", "IMAGE_TEXT"
        elif real == "pdf":
            texto, conv = _pdf(b); fonte = "IMAGE_TEXT" if conv == "ocr" else "DOCUMENT"
        else:
            texto, conv, fonte = html_para_texto(b.decode("utf-8", "replace"))[0], "html", "DOCUMENT"
    except ArquivoInvalido:
        raise
    except Exception as ex:
        raise SemTexto(type(ex).__name__)
    if not texto.strip():
        raise SemTexto("vazio")
    return texto, conv, fonte
