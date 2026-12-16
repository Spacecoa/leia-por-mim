"""Leia por Mim — API principal e webhook do WhatsApp (Evolution API)."""
import os
from fastapi import FastAPI, Request
from app.pipeline.orquestrador import processar_mensagem

app = FastAPI(title="Leia por Mim", version="0.1.0")


@app.get("/saude")
def saude():
    return {"status": "ok"}


@app.post("/webhook")
async def webhook(req: Request):
    """Recebe eventos da Evolution API (mensagens do WhatsApp)."""
    evento = await req.json()
    # TODO: validar tipo de evento, extrair remetente e conteúdo (texto/imagem/áudio)
    # TODO: enfileirar em Celery em vez de processar síncrono
    await processar_mensagem(evento)
    return {"recebido": True}
