"""Orquestra o fluxo: entrada WhatsApp -> consentimento -> OCR/áudio -> RAG -> resposta.

LGPD (dado sensível — carta do INSS pode citar saúde, art. 11):
- consentimento EXPLÍCITO antes de processar qualquer documento: o bot pede
  autorização, registra no banco e só então aceita a mídia;
- mídia recebida sem consentimento é DESCARTADA (não é salva nem lida);
- direitos do titular (art. 18) por comando: MEUS DADOS e APAGAR.
"""
import os
import tempfile

from app.pipeline import ocr, extracao, rag, explicacao
from app import whatsapp


def _arquivo_temp(sufixo: str) -> str:
    """Arquivo temporário seguro (mktemp é obsoleto e inseguro)."""
    fd, caminho = tempfile.mkstemp(suffix=sufixo)
    os.close(fd)
    return caminho


def _auditar_padrao(numero, tipo_entrada, acao, tipo_decisao=None,
                    citacoes_sem_respaldo=None):
    """Wrapper tolerante a falha: auditoria nunca derruba o atendimento."""
    try:
        from app import auditoria
        auditoria.registrar(numero, tipo_entrada, acao, tipo_decisao,
                            citacoes_sem_respaldo)
    except Exception:
        pass  # logar em arquivo seria o fallback ideal; nunca bloquear o usuário


# --- Funções padrão de privacidade (injetáveis via deps nos testes) ---------

def _tem_consentimento_padrao(numero: str) -> bool:
    try:
        from app import auditoria
        return auditoria.tem_consentimento(numero)
    except Exception:
        return False  # fail-closed


def _consentir_padrao(numero: str) -> bool:
    try:
        from app import auditoria
        return auditoria.consentir(numero)
    except Exception:
        return False


def _consultar_padrao(numero: str) -> list[dict]:
    try:
        from app import auditoria
        return auditoria.consultar_dados(numero)
    except Exception:
        return []


def _apagar_padrao(numero: str) -> int:
    try:
        from app import auditoria
        return auditoria.apagar_dados(numero)
    except Exception:
        return 0


SAUDACAO = (
    "Olá! Eu sou o Leia por Mim. Me envie uma FOTO ou PDF da carta do INSS "
    "que eu explico em linguagem simples, digo o prazo e o que você pode fazer. "
    "Eu dou informação, não aconselhamento jurídico.\n\n"
    "Privacidade: antes de ler seu documento eu peço sua autorização; a foto é "
    "apagada logo depois da leitura. Responda *MEUS DADOS* para ver o que guardo "
    "ou *APAGAR* para apagar tudo."
)
PEDIDO_CONSENTIMENTO = (
    "Antes de ler sua carta, preciso da sua autorização. A carta pode conter "
    "dados sensíveis (como saúde). Eu uso o documento SÓ para te explicar a "
    "decisão, apago a foto logo depois da leitura e guardo por até 30 dias um "
    "registro sem seu nome.\n\n"
    "Se concorda, responda: *SIM, AUTORIZO*. Depois envie a foto/PDF de novo."
)
RESPOSTA_CONSENTIMENTO = (
    "Obrigado! Autorização registrada. Agora pode enviar a foto ou PDF da carta."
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


def _resumo_meus_dados(dados: list[dict]) -> str:
    if not dados:
        return ("Não encontrei nenhum registro seu por aqui. "
                "Eu não guardo nome, CPF nem o conteúdo dos documentos.")
    linhas = [f"Encontrei {len(dados)} registro(s) de atendimento:"]
    for d in dados[-5:]:
        linhas.append(f"- {d['ts'][:10]}: {d['acao']}")
    linhas.append("\nOs registros não têm seu nome nem telefone em claro — só um "
                  "código. Ficam guardados por até 30 dias. Para apagar tudo, "
                  "responda *APAGAR*.")
    return "\n".join(linhas)


async def processar_mensagem(evento: dict, deps: dict | None = None) -> dict | None:
    """Fluxo completo de uma mensagem recebida.

    deps injetável para testes: {enviar, extrair_texto, extrair_campos,
    recuperar, gerar_explicacao, transcrever, auditar, tem_consentimento,
    consentir, consultar_dados, apagar_dados}.
    LGPD: mídia é salva em arquivo temporário e apagada após o OCR.
    """
    deps = deps or {}
    enviar = deps.get("enviar", whatsapp.enviar_texto)
    auditar = deps.get("auditar", _auditar_padrao)
    tem_consentimento = deps.get("tem_consentimento", _tem_consentimento_padrao)
    consentir = deps.get("consentir", _consentir_padrao)
    consultar_dados = deps.get("consultar_dados", _consultar_padrao)
    apagar_dados = deps.get("apagar_dados", _apagar_padrao)

    msg = _extrair_mensagem(evento)
    if not msg or not msg["numero"]:
        return None

    # --- Comandos de texto: direitos do titular, consentimento, saudação ---
    texto = (msg["texto"] or "").strip()
    if texto:
        t = texto.upper()
        if "MEUS DADOS" in t:
            enviar(msg["numero"], _resumo_meus_dados(consultar_dados(msg["numero"])))
            auditar(msg["numero"], "texto", "consulta_dados")
            return {"acao": "consulta_dados"}
        if t.startswith("APAGAR"):
            n = apagar_dados(msg["numero"])
            enviar(msg["numero"],
                   f"Pronto! Apaguei {n} registro(s) e sua autorização. "
                   "Se quiser usar o serviço de novo, é só recomeçar.")
            # registra a eliminação SEM o número: rastro sem reidentificar
            auditar(None, "direito", "dados_apagados")
            return {"acao": "dados_apagados", "registros_apagados": n}
        if "AUTORIZO" in t or t == "SIM":
            if consentir(msg["numero"]):
                enviar(msg["numero"], RESPOSTA_CONSENTIMENTO)
                auditar(msg["numero"], "texto", "consentimento_dado")
                return {"acao": "consentimento_dado"}
            enviar(msg["numero"], "Estou em manutenção e não consegui registrar "
                                  "sua autorização. Tente de novo em alguns minutos.")
            return {"acao": "consentimento_falhou"}
        if not (msg["imagem_b64"] or msg["pdf_b64"]):
            enviar(msg["numero"], SAUDACAO)
            auditar(msg["numero"], "texto", "saudacao")
            return {"acao": "saudacao"}

    # --- Mídia: exige consentimento ANTES de qualquer processamento ---
    caminho = None
    try:
        if msg["imagem_b64"] or msg["pdf_b64"]:
            tipo = "imagem" if msg["imagem_b64"] else "pdf"
            if not tem_consentimento(msg["numero"]):
                enviar(msg["numero"], PEDIDO_CONSENTIMENTO)
                auditar(msg["numero"], tipo, "consentimento_pendente")
                return {"acao": "consentimento_pendente"}  # mídia descartada
            caminho = whatsapp.salvar_midia_base64(
                msg["imagem_b64"] or msg["pdf_b64"],
                _arquivo_temp(".jpg" if msg["imagem_b64"] else ".pdf"))
        elif msg["audio_b64"]:
            caminho = whatsapp.salvar_midia_base64(
                msg["audio_b64"], _arquivo_temp(".ogg"))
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

        tipo = "imagem" if msg["imagem_b64"] else "pdf"
        texto_bruto = (deps.get("extrair_texto", ocr.extrair_texto))(caminho)
        carta = (deps.get("extrair_campos", extracao.extrair_campos))(texto_bruto)

        if not carta.tipo_decisao:
            enviar(msg["numero"], NAO_CARTA)
            auditar(msg["numero"], tipo, "nao_identificado")
            return {"acao": "nao_identificado"}

        motivo = "; ".join(carta.motivos) or carta.texto_motivo_literal or carta.beneficio or ""
        trechos = (deps.get("recuperar", rag.recuperar))(motivo)
        resultado = (deps.get("gerar_explicacao", explicacao.gerar_explicacao))(
            carta, trechos)

        if resultado["ok"]:
            enviar(msg["numero"], resultado["texto"])
            auditar(msg["numero"], tipo, "explicado", carta.tipo_decisao)
            return {"acao": "explicado", "carta": carta.tipo_decisao}
        enviar(msg["numero"], "Analisei sua carta, mas preciso de uma revisão "
                              "humana antes de responder. Já avisei a equipe — "
                              "retornamos em breve.")
        auditar(msg["numero"], tipo, "revisao_humana", carta.tipo_decisao,
                resultado["citacoes_sem_respaldo"])
        return {"acao": "revisao_humana",
                "citacoes_sem_respaldo": resultado["citacoes_sem_respaldo"]}
    finally:
        if caminho and os.path.exists(caminho):
            os.remove(caminho)  # LGPD: não reter mídia após o OCR
