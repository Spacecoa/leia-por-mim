"""Cliente mínimo da Evolution API (envio de texto e download de mídia)."""
import base64
import os

import httpx

EVOLUTION_URL = os.getenv("EVOLUTION_URL", "http://localhost:8080")
EVOLUTION_API_KEY = os.getenv("EVOLUTION_API_KEY", "")
EVOLUTION_INSTANCE = os.getenv("EVOLUTION_INSTANCE", "leia-por-mim")


def enviar_texto(numero: str, texto: str, cliente=None) -> dict:
    """Envia mensagem de texto para um número (formato 5511...@s.whatsapp.net)."""
    cliente = cliente or httpx
    r = cliente.post(
        f"{EVOLUTION_URL}/message/sendText/{EVOLUTION_INSTANCE}",
        json={"number": numero, "text": texto},
        headers={"apikey": EVOLUTION_API_KEY},
        timeout=30,
    )
    r.raise_for_status()
    return r.json()


def salvar_midia_base64(b64: str, destino: str) -> str:
    """Salva mídia recebida em base64 (Evolution envia a mídia no payload)."""
    with open(destino, "wb") as f:
        f.write(base64.b64decode(b64))
    return destino
