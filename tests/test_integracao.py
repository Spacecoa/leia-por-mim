"""Teste de integração: pipeline real sobre a carta simulacro.

Duas camadas:
1. Sempre roda: OCR real (pymupdf) sobre o PDF fixture.
2. Só roda com Ollama + Qdrant de pé: extração, RAG e explicação reais —
   valide o LLM contra o gabarito abaixo antes do piloto.

Uso:
    python tests/test_integracao.py            # parcial (sem Ollama/Qdrant)
    # com serviços de pé, roda a integração completa automaticamente

Para rodar com uma CARTA REAL anonimizada:
    export CARTA_TESTE=/caminho/da/carta.pdf
    python tests/test_integracao.py
"""
import os
import sys
from pathlib import Path

import httpx

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "backend"))

from app.pipeline.ocr import extrair_texto
from app.pipeline.extracao import extrair_campos
from app.pipeline.rag import recuperar
from app.pipeline.explicacao import gerar_explicacao

CARTA = os.getenv("CARTA_TESTE", str(RAIZ / "tests" / "fixtures" / "carta_inss_simulacro.pdf"))

if not os.getenv("CARTA_TESTE") and not Path(CARTA).exists():
    sys.path.insert(0, str(RAIZ / "tests"))
    from gerar_simulacro import gerar
    gerar(CARTA)

# Gabarito da carta simulacro (e referência para cartas reais de indeferimento)
GABARITO = {"tipo_decisao": "indeferimento", "numero_beneficio": "987.654.321-0"}


def servico_ok(url: str) -> bool:
    try:
        return httpx.get(url, timeout=3).status_code == 200
    except Exception:
        return False


def teste_ocr_real():
    texto = extrair_texto(CARTA)
    assert "INDEFERIMENTO" in texto.upper(), "OCR não capturou a decisão"
    assert "8.213" in texto, "OCR não capturou a lei citada"
    print(f"OK  integracao: OCR real leu {len(texto)} caracteres de {Path(CARTA).name}")
    return texto


def teste_pipeline_completo(texto: str):
    carta = extrair_campos(texto)
    print(f"    extração real: {carta.model_dump_json()}")
    assert carta.tipo_decisao == GABARITO["tipo_decisao"], \
        f"LLM classificou '{carta.tipo_decisao}', gabarito '{GABARITO['tipo_decisao']}'"

    trechos = recuperar("; ".join(carta.motivos) or "incapacidade")
    assert trechos, "RAG não retornou trechos — corpus ingerido? (scripts/ingerir_corpus.py)"

    resultado = gerar_explicacao(carta, trechos)
    assert resultado["ok"], f"explicação reprovada na checagem: {resultado['citacoes_sem_respaldo']}"
    print("    explicação aprovada na checagem de citações:")
    print("   ", resultado["texto"][:400].replace("\n", "\n    "))
    print("OK  integracao: pipeline completo ponta a ponta")


if __name__ == "__main__":
    texto = teste_ocr_real()
    ollama = servico_ok("http://localhost:11434/api/tags")
    qdrant = servico_ok("http://localhost:6333/collections")
    if ollama and qdrant:
        teste_pipeline_completo(texto)
    else:
        print(f"SKIP pipeline completo: Ollama={'ok' if ollama else 'ausente'}, "
              f"Qdrant={'ok' if qdrant else 'ausente'}")
        print("     Suba com: docker compose up -d && python scripts/ingerir_corpus.py")
    print("\nTeste de integração concluído.")
