"""WhatsApp do Leia por Mim — agora um wrapper fino sobre o colosso-core.

Mantido por compatibilidade: a lógica real vive em colosso_core.whatsapp.
"""
import os

from colosso_core.whatsapp import enviar_texto as _enviar, salvar_midia_base64

EVOLUTION_INSTANCE = os.getenv("EVOLUTION_INSTANCE", "leia-por-mim")


def enviar_texto(numero: str, texto: str, cliente=None) -> dict:
    return _enviar(numero, texto, instancia=EVOLUTION_INSTANCE, cliente=cliente)
