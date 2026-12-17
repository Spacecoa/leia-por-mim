"""Extração de campos estruturados da carta do INSS via LLM (JSON estrito)."""
import json
import os
import re
from pathlib import Path

import httpx
from pydantic import BaseModel, ValidationError

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
LLM_MODEL = os.getenv("LLM_MODEL", "qwen2.5:14b-instruct-q4_K_M")
PROMPTS_DIR = Path(os.getenv("PROMPTS_DIR", Path(__file__).resolve().parents[3] / "prompts"))
PROMPT_PATH = PROMPTS_DIR / "extracao.txt"

TIPOS_VALIDOS = {"indeferimento", "exigencia", "concessao", "cessacao", "outro"}


class CartaINSS(BaseModel):
    tipo_decisao: str | None = None   # indeferimento | exigencia | concessao | cessacao | outro
    beneficio: str | None = None
    motivos: list[str] = []
    data_carta: str | None = None     # AAAA-MM-DD
    numero_beneficio: str | None = None
    texto_motivo_literal: str | None = None


def _carregar_prompt() -> str:
    return PROMPT_PATH.read_text(encoding="utf-8")


def _extrair_json(resposta: str) -> dict:
    """Tenta parsear a resposta do LLM como JSON; isola bloco entre chaves se necessário."""
    resposta = resposta.strip()
    try:
        return json.loads(resposta)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", resposta, re.DOTALL)
        if match:
            return json.loads(match.group(0))
        raise ValueError(f"LLM não retornou JSON válido: {resposta[:200]}")


def _validar(dados: dict) -> CartaINSS:
    carta = CartaINSS(**dados)
    if carta.tipo_decisao and carta.tipo_decisao not in TIPOS_VALIDOS:
        carta.tipo_decisao = "outro"
    return carta


def chamar_llm(prompt: str, texto: str) -> str:
    """Chama o Ollama. Função isolada para permitir mock nos testes."""
    r = httpx.post(
        f"{OLLAMA_URL}/api/generate",
        json={"model": LLM_MODEL, "prompt": f"{prompt}\n\nDOCUMENTO:\n{texto}",
              "stream": False, "format": "json"},
        timeout=180,
    )
    r.raise_for_status()
    return r.json()["response"]


def extrair_campos(texto_bruto: str, llm=chamar_llm, tentativas: int = 2) -> CartaINSS:
    """Extrai campos da carta via LLM; valida com Pydantic e retenta se falhar."""
    prompt = _carregar_prompt()
    ultimo_erro: Exception | None = None
    for _ in range(tentativas):
        try:
            resposta = llm(prompt, texto_bruto)
            return _validar(_extrair_json(resposta))
        except (ValueError, ValidationError, httpx.HTTPError) as e:
            ultimo_erro = e
    raise RuntimeError(f"Falha na extração após {tentativas} tentativas: {ultimo_erro}")
