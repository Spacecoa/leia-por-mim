"""OCR de fotos e PDFs de documentos.

Estratégia:
- PDF com texto embutido: extração direta (pymupdf), sem OCR.
- PDF escaneado ou imagem: PaddleOCR (lang="pt") com pré-processamento.
- LGPD: quem chama deve apagar o arquivo original após o uso.
"""
import os
from pathlib import Path

_ocr_engine = None  # PaddleOCR é pesado: instanciar uma vez só


def _get_ocr():
    global _ocr_engine
    if _ocr_engine is None:
        from paddleocr import PaddleOCR
        _ocr_engine = PaddleOCR(lang="pt", use_angle_cls=True, show_log=False)
    return _ocr_engine


def _preprocessar(caminho: str, saida: str) -> str:
    """Foto de celular -> escala de cinza + contraste, melhora muito o OCR."""
    from PIL import Image, ImageOps
    img = Image.open(caminho)
    img = ImageOps.exif_transpose(img)  # respeita rotação da câmera
    img = ImageOps.autocontrast(img.convert("L"))
    img.save(saida)
    return saida


def _texto_de_pdf(caminho: str) -> str:
    """Extrai texto embutido do PDF; retorna '' se for escaneado."""
    import fitz  # pymupdf
    with fitz.open(caminho) as doc:
        return "\n".join(pagina.get_text() for pagina in doc).strip()


def _ocr_imagem(caminho: str) -> str:
    resultado = _get_ocr().ocr(caminho, cls=True)
    linhas = []
    for bloco in resultado or []:
        for linha in bloco or []:
            linhas.append(linha[1][0])
    return "\n".join(linhas)


def extrair_texto(caminho: str, ocr=None, extrator_pdf=_texto_de_pdf) -> str:
    """Retorna o texto bruto de imagem ou PDF.

    `ocr` e `extrator_pdf` injetáveis para testes.
    """
    ext = Path(caminho).suffix.lower()
    ocr = ocr or _ocr_imagem
    if ext == ".pdf":
        texto = extrator_pdf(caminho)
        if texto:
            return texto
        # PDF escaneado: converter páginas em imagem seria aqui (pdf2image);
        # por ora, OCR direto falha — sinalizar claramente.
        raise ValueError("PDF sem texto embutido: conversão para imagem pendente")
    if ext in {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tiff"}:
        tmp = f"{caminho}.prep.png"
        try:
            return ocr(_preprocessar(caminho, tmp))
        finally:
            if os.path.exists(tmp):
                os.remove(tmp)
    raise ValueError(f"Formato não suportado: {ext}")
