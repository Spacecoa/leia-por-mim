"""Worker Celery: fila de processamento de mensagens.

O webhook (main.py) só valida e enfileira; OCR, LLM e RAG rodam aqui,
fora do ciclo de resposta do WhatsApp (que tem timeout curto).
"""
import asyncio
import os

from celery import Celery

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")

celery = Celery("leia_por_mim", broker=REDIS_URL, backend=REDIS_URL)
celery.conf.update(task_acks_late=True, worker_prefetch_multiplier=1)


@celery.task(bind=True, max_retries=2, default_retry_delay=30)
def processar_evento(self, evento: dict) -> dict | None:
    """Processa um evento do WhatsApp de forma assíncrona.

    Retenta até 2x em falhas transitórias (rede, LLM ocupado).
    Erros definitivos (documento ilegível etc.) são tratados no orquestrador.
    """
    from app.pipeline.orquestrador import processar_mensagem
    try:
        return asyncio.run(processar_mensagem(evento))
    except Exception as exc:  # falha inesperada: retenta
        raise self.retry(exc=exc)
