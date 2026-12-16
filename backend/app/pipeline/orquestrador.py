"""Orquestra o fluxo: entrada WhatsApp -> OCR/áudio -> extração -> RAG -> resposta."""
import os
import tempfile

from app.pipeline import ocr, extracao, rag, explicacao
from app import whatsapp

SAUDACAO = (
    "Olá! Eu sou o Leia por Mim. Me envie uma FOTO ou PDF da carta do INSS "
    "que eu explico em linguagem simples, digo o prazo e o que você pode fazer. "
    "Eu dou informação, não aconselhamento jurídico. "
    "Ao enviar um documento, você concorda com o processamento dos dados "
    "(guardamos por até 30 dias e depois apagamos)."
)
NAO_CARTA = (
    "Não consegui identificar uma carta do INSS nesse documento. "
    "Se for outro assunto, ainda não consigo ajudar — mas estou aprendendo."
)


def _extrair_mensagem(evento: dict) -> dict | None:
    """Normaliza o evento messages.upsert da Evolution API."""
    if evento.get("event") != "messages.upsert":
        return None
    dados = evento.get("data", {})
    chave = dados.get("key", {})
    if chave.get("fromMe"):
        return None
    msg = dados.get("message", {})
    return {
        "numero": chave.get("remoteJid", ""),
        "texto": msg.get("conversation")
                 or msg.get("extendedTextMessage", {}).get("text"),
        "imagem_b64": msg.get("imageMessage", {}).get("base64"),
        "pdf_b64": msg.get("documentMessage", {}).get("base64"),
        "audio_b64": msg.get("audioMessage", {}).get("base64"),
    }


async def processar_mensagem(evento: dict, deps: dict | None = None) -> dict | None:
    """Fluxo completo de uma mensagem recebida.

    deps injetável para testes: {enviar, extrair_texto, extrair_campos,
    recuperar, gerar_explicacao, transcrever}.
    LGPD: mídia é salva em arquivo temporário e apagada após o OCR.
    """
    deps = deps or {}
    enviar = deps.get("enviar", whatsapp.enviar_texto)

    msg = _extrair_mensagem(evento)
    if not msg or not msg["numero"]:
        return None

    # Texto puro: saudação/instrução (documentos chegam como mídia)
    if msg["texto"] and not (msg["imagem_b64"] or msg["pdf_b64"]):
        enviar(msg["numero"], SAUDACAO)
        return {"acao": "saudacao"}

    caminho = None
    try:
        if msg["imagem_b64"]:
            caminho = whatsapp.salvar_midia_base64(
                msg["imagem_b64"], tempfile.mktemp(suffix=".jpg"))
        elif msg["pdf_b64"]:
            caminho = whatsapp.salvar_midia_base64(
                msg["pdf_b64"], tempfile.mktemp(suffix=".pdf"))
        elif msg["audio_b64"]:
            caminho = whatsapp.salvar_midia_base64(
                msg["audio_b64"], tempfile.mktemp(suffix=".ogg"))
            transcrever = deps.get("transcrever")
            if transcrever is None:
                from app.pipeline.audio import transcrever
            fala = transcrever(caminho)
            if not fala:
                enviar(msg["numero"], "Não consegui entender o áudio. "
                                      "Pode tentar de novo ou enviar foto da carta?")
                return {"acao": "audio_ilegivel"}
            enviar(msg["numero"],
                   f"Entendi que você disse: \"{fala[:300]}\"\n\n"
                   "Para eu analisar sua carta do INSS, preciso de uma FOTO ou "
                   "PDF dela. Pode enviar?")
            return {"acao": "audio_transcrito", "transcricao": fala}
        else:
            return None

        texto_bruto = (deps.get("extrair_texto", ocr.extrair_texto))(caminho)
        carta = (deps.get("extrair_campos", extracao.extrair_campos))(texto_bruto)

        if not carta.tipo_decisao:
            enviar(msg["numero"], NAO_CARTA)
            return {"acao": "nao_identificado"}

        motivo = "; ".join(carta.motivos) or carta.texto_motivo_literal or carta.beneficio or ""
        trechos = (deps.get("recuperar", rag.recuperar))(motivo)
        resultado = (deps.get("gerar_explicacao", explicacao.gerar_explicacao))(
            carta, trechos)

        if resultado["ok"]:
            enviar(msg["numero"], resultado["texto"])
            return {"acao": "explicado", "carta": carta.tipo_decisao}
        enviar(msg["numero"], "Analisei sua carta, mas preciso de uma revisão "
                              "humana antes de responder. Já avisei a equipe — "
                              "retornamos em breve.")
        return {"acao": "revisao_humana",
                "citacoes_sem_respaldo": resultado["citacoes_sem_respaldo"]}
    finally:
        if caminho and os.path.exists(caminho):
            os.remove(caminho)  # LGPD: não reter mídia após o OCR
