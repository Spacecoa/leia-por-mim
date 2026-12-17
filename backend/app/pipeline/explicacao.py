"""Geração da explicação em linguagem simples e da minuta de recurso."""
import os
from pathlib import Path

from app.pipeline.extracao import CartaINSS, chamar_llm
from app.pipeline.rag import checar_citacoes

PROMPTS_DIR = Path(os.getenv("PROMPTS_DIR", Path(__file__).resolve().parents[3] / "prompts"))
PROMPT_PATH = PROMPTS_DIR / "explicacao.txt"

AVISO_SEM_RESPOSTA = (
    "\n\n[AVISO INTERNO: uma ou mais citações não foram confirmadas na base legal. "
    "Esta resposta precisa de revisão humana antes de ser enviada.]"
)


def _montar_contexto(trechos: list[dict]) -> str:
    return "\n\n".join(
        f"[{t.get('lei', '?')}, {t.get('artigo', '?')}]\n{t.get('texto', '')}"
        for t in trechos
    )


def gerar_explicacao(carta: CartaINSS, trechos: list[dict],
                     llm=chamar_llm, tentativas: int = 2) -> dict:
    """Gera explicação simples com RAG + checagem de citações integradas.

    Fluxo (tripla verificação, camadas 2 e 3):
    1. LLM gera explicação usando SOMENTE os trechos recuperados.
    2. checar_citacoes confere cada citação contra o corpus.
    3. Se houver citação sem respaldo: retenta 1x com aviso; persistindo,
       marca a resposta para revisão humana (não envia como válida).

    Retorna {texto, ok, citacoes_sem_respaldo, revisao_humana}.
    """
    prompt_base = PROMPT_PATH.read_text(encoding="utf-8")
    contexto = _montar_contexto(trechos)
    dados = carta.model_dump_json()

    texto = ""
    for tentativa in range(tentativas):
        reforco = ("" if tentativa == 0 else
                   "\nATENÇÃO: na tentativa anterior você citou lei/artigo que NÃO "
                   "está nos trechos fornecidos. Cite apenas o que está no contexto.")
        prompt = (f"{prompt_base}{reforco}\n\nTRECHOS DE LEI DISPONÍVEIS:\n{contexto}"
                  f"\n\nDADOS DA CARTA:\n{dados}")
        texto = llm(prompt, "").strip()
        checagem = checar_citacoes(texto, trechos)
        if checagem["ok"]:
            return {"texto": texto, "ok": True, "citacoes_sem_respaldo": [],
                    "revisao_humana": False}

    return {"texto": texto + AVISO_SEM_RESPOSTA, "ok": False,
            "citacoes_sem_respaldo": checagem["citacoes_sem_respaldo"],
            "revisao_humana": True}


def gerar_minuta(carta: CartaINSS, trechos: list[dict], saida_docx: str,
                 llm=chamar_llm) -> str:
    """Gera minuta de recurso administrativo ao INSS em DOCX.

    A fundamentação usa apenas os trechos RAG (já checados). O LLM redige os
    fatos a partir dos dados estruturados da carta; dados pessoais do segurado
    ficam em branco para preenchimento manual (LGPD: minimização).
    """
    from docx import Document

    contexto = _montar_contexto(trechos)
    prompt = (
        "Redija os FATOS E FUNDAMENTOS de um recurso administrativo ao INSS, "
        "em linguagem formal porém clara, com base APENAS nos dados e trechos "
        "de lei abaixo. Cite lei e artigo de cada fundamento. Máximo 30 linhas.\n\n"
        f"TRECHOS DE LEI:\n{contexto}\n\n"
        f"DADOS DA CARTA:\n{carta.model_dump_json()}"
    )
    fundamentos = llm(prompt, "").strip()

    doc = Document()
    doc.add_heading("RECURSO ADMINISTRATIVO — INSS", level=1)
    doc.add_paragraph("À Junta de Recursos da Previdência Social")
    doc.add_paragraph("Recorrente: ______________________________ (preencher)")
    doc.add_paragraph("CPF: ____________________  NB: "
                      f"{carta.numero_beneficio or '____________________'}")
    doc.add_heading("Dos fatos e fundamentos", level=2)
    doc.add_paragraph(fundamentos)
    doc.add_heading("Do pedido", level=2)
    doc.add_paragraph(
        "Diante do exposto, requer a reforma da decisão de "
        f"{carta.tipo_decisao or 'indeferimento'} referente ao benefício "
        f"{carta.beneficio or ''}, com a concessão do benefício ou, "
        "subsidiariamente, a realização de nova análise."
    )
    doc.add_paragraph("\nLocal, ____/____/______.  Assinatura: ____________________")
    doc.save(saida_docx)
    return saida_docx
