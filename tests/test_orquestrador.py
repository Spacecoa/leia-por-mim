"""Testes do orquestrador e do OCR com dependências mockadas.

Uso: python tests/test_orquestrador.py
"""
import asyncio
import base64
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from app.pipeline.orquestrador import processar_mensagem, _extrair_mensagem
from app.pipeline.ocr import extrair_texto
from app.pipeline.extracao import CartaINSS

# PNG 1x1 mínimo, só para o fluxo de mídia
PNG_B64 = ("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJ"
           "AAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg==")


def evento_imagem():
    return {
        "event": "messages.upsert",
        "data": {
            "key": {"remoteJid": "5511999999999@s.whatsapp.net", "fromMe": False},
            "message": {"imageMessage": {"base64": PNG_B64}},
        },
    }


def deps_felizes(enviadas):
    def enviar(numero, texto):
        enviadas.append((numero, texto))
    return {
        "enviar": enviar,
        "extrair_texto": lambda c: "texto da carta",
        "extrair_campos": lambda t: CartaINSS(tipo_decisao="indeferimento",
                                              motivos=["renda per capita"]),
        "recuperar": lambda m: [{"lei": "Lei 8.742/1993", "artigo": "art. 20",
                                 "texto": "Art. 20. ..."}],
        "gerar_explicacao": lambda carta, trechos: {
            "ok": True, "texto": "Explicação simples (Lei 8.742/93, art. 20).",
            "citacoes_sem_respaldo": []},
    }


def teste_fluxo_completo():
    enviadas = []
    r = asyncio.run(processar_mensagem(evento_imagem(), deps_felizes(enviadas)))
    assert r["acao"] == "explicado"
    assert enviadas and "Explicação simples" in enviadas[0][1]
    print("OK  orquestrador: foto -> explicação enviada")


def teste_saudacao():
    enviadas = []
    evento = {"event": "messages.upsert",
              "data": {"key": {"remoteJid": "5511@s.whatsapp.net", "fromMe": False},
                       "message": {"conversation": "oi"}}}
    r = asyncio.run(processar_mensagem(evento, {"enviar": lambda n, t: enviadas.append(t)}))
    assert r["acao"] == "saudacao" and "Leia por Mim" in enviadas[0]
    print("OK  orquestrador: texto puro -> saudação com aviso LGPD")


def teste_ignora_propria():
    evento = {"event": "messages.upsert",
              "data": {"key": {"remoteJid": "x", "fromMe": True}, "message": {}}}
    assert _extrair_mensagem(evento) is None
    print("OK  orquestrador: mensagem própria ignorada (evita loop)")


def teste_ocr_roteamento(tmpdir="/tmp"):
    # PDF com texto embutido -> usa extrator de PDF, não OCR
    texto = extrair_texto("qualquer.pdf", ocr=lambda c: "OCR",
                          extrator_pdf=lambda c: "TEXTO DO PDF")
    assert texto == "TEXTO DO PDF"
    print("OK  ocr: PDF com texto não passa pelo OCR")


def teste_audio_transcrito():
    enviadas = []
    evento = {"event": "messages.upsert",
              "data": {"key": {"remoteJid": "5511@s.whatsapp.net", "fromMe": False},
                       "message": {"audioMessage": {"base64": PNG_B64}}}}
    deps = {"enviar": lambda n, t: enviadas.append(t),
            "transcrever": lambda c: "recebi uma carta do INSS e não entendi nada"}
    r = asyncio.run(processar_mensagem(evento, deps))
    assert r["acao"] == "audio_transcrito"
    assert "recebi uma carta" in enviadas[0]
    print("OK  orquestrador: áudio transcrito -> orientação")


def teste_worker_enfileira():
    from app.worker import celery, processar_evento
    celery.conf.update(task_always_eager=True)
    # injeta deps não é possível via task; aqui validamos só o despacho
    enviadas = []
    evento = {"event": "messages.upsert",
              "data": {"key": {"remoteJid": "5511@s.whatsapp.net", "fromMe": True},
                       "message": {}}}
    r = processar_evento.apply(args=[evento])
    assert r.successful() and r.result is None  # fromMe -> ignorado
    print("OK  worker: task Celery executa e ignora mensagem própria")


if __name__ == "__main__":
    teste_fluxo_completo()
    teste_saudacao()
    teste_ignora_propria()
    teste_ocr_roteamento()
    teste_audio_transcrito()
    teste_worker_enfileira()
    print("\nTodos os testes do orquestrador passaram.")
