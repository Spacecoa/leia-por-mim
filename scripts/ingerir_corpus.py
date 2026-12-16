"""Ingestão do corpus legal: download das fontes oficiais (Planalto/gov.br),
chunking por artigo e carga no Qdrant.

Uso:
    python scripts/ingerir_corpus.py            # baixa, fatia e sobe no Qdrant
    python scripts/ingerir_corpus.py --offline  # só baixa e fatia (testes)

Cada chunk: {lei, artigo, data_versao, hash, texto}. Nunca rastrear a web:
as URLs abaixo são curadas (tripla verificação, camada 1).
"""
import csv
import hashlib
import re
import sys
from datetime import date
from html.parser import HTMLParser
from pathlib import Path

import httpx

CORPUS_DIR = Path(__file__).resolve().parents[1] / "corpus"
MANIFEST = CORPUS_DIR / "manifest.csv"

# Fontes oficiais curadas (Planalto). Adicionar novas fontes exige revisão humana.
FONTES = [
    {"lei": "Lei 8.213/1991", "arquivo": "l8213.txt",
     "url": "https://www.planalto.gov.br/ccivil_03/leis/l8213cons.htm"},
    {"lei": "Lei 8.742/1993", "arquivo": "l8742.txt",
     "url": "https://www.planalto.gov.br/ccivil_03/leis/l8742.htm"},
    {"lei": "Decreto 3.048/1999", "arquivo": "d3048.txt",
     "url": "https://www.planalto.gov.br/ccivil_03/decreto/d3048.htm"},
]


class _ExtratorHTML(HTMLParser):
    """Remove tags e entidades, preservando o texto."""

    def __init__(self):
        super().__init__()
        self.partes: list[str] = []
        self.pular = False

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self.pular = True

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self.pular = False

    def handle_data(self, data):
        if not self.pular:
            self.partes.append(data)

    def texto(self) -> str:
        return "".join(self.partes)


def baixar_fonte(fonte: dict) -> str:
    r = httpx.get(fonte["url"], timeout=60, follow_redirects=True,
                  headers={"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) "
                                         "AppleWebKit/537.36 (KHTML, like Gecko) "
                                         "Chrome/126.0 Safari/537.36",
                           "Accept": "text/html,application/xhtml+xml"})
    r.raise_for_status()
    r.encoding = r.charset_encoding or "latin-1"
    p = _ExtratorHTML()
    p.feed(r.text)
    texto = re.sub(r"\n{3,}", "\n\n", p.texto())
    (CORPUS_DIR / fonte["arquivo"]).write_text(texto, encoding="utf-8")
    return texto


def fatiar_por_artigo(texto: str, lei: str) -> list[dict]:
    """Um chunk por artigo: 'Art. 42. ...' até o próximo 'Art.'"""
    partes = re.split(r"(?=Art\.\s*\d+)", texto)
    chunks = []
    for parte in partes:
        parte = parte.strip()
        m = re.match(r"Art\.\s*(\d+)", parte)
        if m and len(parte) > 30:
            chunks.append({
                "lei": lei,
                "artigo": f"art. {m.group(1)}",
                "data_versao": date.today().isoformat(),
                "hash": hashlib.sha256(parte.encode()).hexdigest()[:16],
                "texto": parte[:4000],  # teto de segurança por chunk
            })
    return chunks


def subir_qdrant(chunks: list[dict]) -> None:
    import os
    from qdrant_client import QdrantClient
    from qdrant_client.models import Distance, PointStruct, VectorParams

    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
    from app.pipeline.rag import embed

    colecao = os.getenv("QDRANT_COLLECTION", "corpus_legal")
    cliente = QdrantClient(url=os.getenv("QDRANT_URL", "http://localhost:6333"))
    existentes = {c.name for c in cliente.get_collections().collections}
    amostra = embed("teste de dimensão")
    if colecao not in existentes:
        cliente.create_collection(colecao, vectors_config=VectorParams(
            size=len(amostra), distance=Distance.COSINE))
    pontos = [
        PointStruct(id=abs(hash(c["hash"])) % (2**63),
                    vector=embed(c["texto"]),
                    payload=c)
        for c in chunks
    ]
    for i in range(0, len(pontos), 100):
        cliente.upsert(colecao, points=pontos[i:i + 100])
    print(f"Qdrant: {len(pontos)} chunks carregados em '{colecao}'.")


def registrar_manifest(fonte: dict, texto: str, n_chunks: int) -> None:
    nova = not MANIFEST.exists()
    with MANIFEST.open("a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if nova:
            w.writerow(["lei", "arquivo", "fonte", "data_download", "sha256", "chunks"])
        w.writerow([fonte["lei"], fonte["arquivo"], fonte["url"],
                    date.today().isoformat(),
                    hashlib.sha256(texto.encode()).hexdigest(), n_chunks])


def main() -> None:
    offline = "--offline" in sys.argv
    CORPUS_DIR.mkdir(exist_ok=True)
    todos = []
    for fonte in FONTES:
        texto = baixar_fonte(fonte)
        chunks = fatiar_por_artigo(texto, fonte["lei"])
        registrar_manifest(fonte, texto, len(chunks))
        print(f"{fonte['lei']}: {len(chunks)} artigos extraídos")
        todos.extend(chunks)
    if not offline:
        subir_qdrant(todos)
    print("Concluído.")


if __name__ == "__main__":
    main()
