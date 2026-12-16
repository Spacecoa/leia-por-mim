"""Recuperação de fundamentos legais (RAG sobre corpus curado e versionado)."""
import os
import re

import httpx

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
QDRANT_URL = os.getenv("QDRANT_URL", "http://localhost:6333")
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "bge-m3")
COLECAO = os.getenv("QDRANT_COLLECTION", "corpus_legal")


def embed(texto: str) -> list[float]:
    """Gera embedding via Ollama (bge-m3)."""
    r = httpx.post(f"{OLLAMA_URL}/api/embed",
                   json={"model": EMBEDDING_MODEL, "input": texto}, timeout=120)
    r.raise_for_status()
    return r.json()["embeddings"][0]


def recuperar(motivo_legal: str, top_k: int = 5, qdrant=None) -> list[dict]:
    """Busca artigos aplicáveis no Qdrant.

    Cada resultado: {texto, lei, artigo, data_versao, score}.
    Regra: o gerador SÓ pode afirmar o que estiver nestes trechos.
    `qdrant` injetável para testes (mock do QdrantClient).
    """
    if qdrant is None:
        from qdrant_client import QdrantClient
        qdrant = QdrantClient(url=QDRANT_URL)
    vetor = embed(motivo_legal)
    hits = qdrant.query_points(collection_name=COLECAO, query=vetor, limit=top_k,
                               with_payload=True)
    return [{**h.payload, "score": h.score} for h in hits.points]


def extrair_citacoes(texto: str) -> list[str]:
    """Extrai citações no formato 'Lei 8.213/91, art. 42' ou similares."""
    padrao = r"(?:Lei|Decreto|IN)\s*n?[ºo]?\s*[\d./-]+\s*,?\s*art(?:igo)?\.?\s*\d+"
    return re.findall(padrao, texto, flags=re.IGNORECASE)


def _chaves_fontes(trechos: list[dict]) -> set[tuple[str, str]]:
    """Conjunto de (lei_normalizada, numero_artigo) presentes no corpus."""
    chaves = set()
    for t in trechos:
        lei = re.sub(r"[^\d]", "", (t.get("lei") or "").split("/")[0])
        arts = re.findall(r"\d+", t.get("artigo") or "")
        for art in arts[:1]:  # artigo principal (ignora parágrafo/inciso)
            if lei and art:
                chaves.add((lei, art))
    return chaves


def checar_citacoes(explicacao: str, trechos: list[dict]) -> dict:
    """Camada 3 da tripla verificação: confere se cada citação da explicação
    tem respaldo nos trechos recuperados — a lei E o artigo precisam constar
    no corpus (citar artigo certo da lei errada não passa).

    Retorna {ok, citacoes_sem_respaldo, explicacao}.
    """
    chaves = _chaves_fontes(trechos)
    sem_respaldo = []
    for cit in extrair_citacoes(explicacao):
        lei = re.sub(r"[^\d]", "", cit.split(",")[0].split("/")[0])
        art = re.findall(r"\d+", re.split(r"art", cit, flags=re.IGNORECASE)[-1])
        if (lei, art[0] if art else "") not in chaves:
            sem_respaldo.append(cit)
    return {
        "ok": not sem_respaldo,
        "citacoes_sem_respaldo": sem_respaldo,
        "explicacao": explicacao,
    }
