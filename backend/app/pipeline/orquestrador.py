"""Orquestra o fluxo: entrada WhatsApp -> OCR/áudio -> extração -> RAG -> resposta."""
from app.pipeline import ocr, extracao, rag, explicacao


async def processar_mensagem(evento: dict) -> None:
    """Fluxo completo de uma mensagem recebida.

    Etapas:
    1. Identificar tipo de mídia (texto / imagem / áudio / PDF)
    2. Imagem/PDF -> OCR (PaddleOCR); áudio -> Whisper.cpp
    3. Classificar: é carta do INSS? qual o tipo de decisão?
    4. Extrair campos estruturados (JSON)
    5. Recuperar fundamentos legais (RAG)
    6. Gerar explicação simples com citações + checagem
    7. Responder no WhatsApp e oferecer minuta de recurso
    """
    # TODO: implementar etapas 1-7
    raise NotImplementedError("ver pipeline/ocr.py, extracao.py, rag.py, explicacao.py")
