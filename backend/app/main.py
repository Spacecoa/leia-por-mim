"""Leia por Mim — API principal e webhook do WhatsApp (Evolution API).

O webhook só valida e enfileira no Celery (resposta imediata à Evolution API);
o processamento pesado acontece no worker.

SEGURANÇA: defina WEBHOOK_TOKEN no .env e configure o mesmo valor na Evolution
API — requisições sem o token são recusadas (qualquer um poderia fingir ser o
WhatsApp e fazer o bot disparar mensagens ou gastar processamento).
"""
import os

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.worker import processar_evento

app = FastAPI(title="Leia por Mim", version="0.1.0")
WEBHOOK_TOKEN = os.getenv("WEBHOOK_TOKEN", "")


@app.get("/saude")
def saude():
    return {"status": "ok"}


@app.post("/webhook")
async def webhook(req: Request):
    """Recebe eventos da Evolution API e enfileira para processamento."""
    if WEBHOOK_TOKEN and req.headers.get("x-webhook-token") != WEBHOOK_TOKEN:
        return JSONResponse({"erro": "não autorizado"}, status_code=401)
    evento = await req.json()
    if evento.get("event") == "messages.upsert":
        processar_evento.delay(evento)
    return {"recebido": True}
