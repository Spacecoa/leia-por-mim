"""Geração da explicação em linguagem simples e da minuta de recurso."""
from app.pipeline.extracao import CartaINSS


def gerar_explicacao(carta: CartaINSS, trechos: list[dict]) -> str:
    """Explicação com estrutura fixa: decisão / motivo simples / prazo (30 dias) /
    o que fazer / aviso de que é informação, não aconselhamento jurídico.
    Toda afirmação jurídica com citação (Lei/art.)."""
    # TODO: prompt em prompts/explicacao.txt + Ollama
    raise NotImplementedError


def gerar_minuta(carta: CartaINSS, trechos: list[dict], saida_docx: str) -> str:
    """Preenche template de recurso administrativo (docxtpl) e retorna o caminho."""
    # TODO: template em templates/recurso_inss.docx
    raise NotImplementedError
