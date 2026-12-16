"""OCR de fotos e PDFs de documentos (PaddleOCR, português)."""


def extrair_texto(caminho_arquivo: str) -> str:
    """Retorna o texto bruto de uma imagem ou PDF.

    Notas:
    - Pré-processar fotos de celular (rotação, contraste) antes do OCR.
    - Após o OCR, apagar o arquivo original (LGPD: minimização de dados).
    """
    # TODO: PaddleOCR(lang="pt") + pré-processamento
    raise NotImplementedError
