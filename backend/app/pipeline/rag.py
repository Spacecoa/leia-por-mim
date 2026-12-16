"""Recuperação de fundamentos legais (RAG sobre corpus curado e versionado)."""


def recuperar(motivo_legal: str, top_k: int = 5) -> list[dict]:
    """Busca artigos aplicáveis no Qdrant.

    Cada resultado deve conter: texto do artigo, lei, artigo, data da versão.
    Regra: o gerador SÓ pode afirmar o que estiver nestes trechos.
    """
    # TODO: embedding (bge-m3) + busca no Qdrant com metadados
    raise NotImplementedError


def checar_citacoes(explicacao: str, trechos: list[dict]) -> str:
    """Segundo passe: remove/sinaliza afirmações sem respaldo nos trechos."""
    # TODO: verificação citação a citação (tripla verificação, camada 3)
    raise NotImplementedError
