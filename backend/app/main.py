"""Leia por Mim — API principal e webhook do WhatsApp (Evolution API).

O webhook só valida e enfileira no Celery (resposta imediata à Evolution API);
o processamento pesado acontece no worker.
"""
from fastapi import FastAPI, Request

from app.worker import processar_evento

app = FastAPI(title="Leia por Mim", version="0.1.0")


@app.get("/saude")
def saude():
    return {"status": "ok"}


@app.post("/webhook")
async def webhook(req: Request):
    """Recebe eventos da Evolution API e enfileira para processamento."""
    evento = await req.json()
    if evento.get("event") == "messages.upsert":
        processar_evento.delay(evento)
    return {"recebido": True}
