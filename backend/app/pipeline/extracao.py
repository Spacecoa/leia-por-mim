"""Extração de campos estruturados da carta do INSS via LLM (JSON estrito)."""
from pydantic import BaseModel


class CartaINSS(BaseModel):
    tipo_decisao: str | None = None   # indeferimento | exigencia | concessao | cessacao | outro
    beneficio: str | None = None
    motivos: list[str] = []
    data_carta: str | None = None     # AAAA-MM-DD
    numero_beneficio: str | None = None
    texto_motivo_literal: str | None = None


def extrair_campos(texto_bruto: str) -> CartaINSS:
    """Chama o LLM com o prompt em prompts/extracao.txt e valida o JSON."""
    # TODO: carregar prompt, chamar Ollama, validar com CartaINSS
    raise NotImplementedError
