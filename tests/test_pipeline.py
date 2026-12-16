"""Testes do pipeline com LLM mockado (não exige Ollama/Qdrant rodando).

Uso: python tests/test_pipeline.py
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from app.pipeline.extracao import extrair_campos, _extrair_json, _validar
from app.pipeline.rag import extrair_citacoes, checar_citacoes
from carta_exemplo import CARTA_EXEMPLO


def llm_mock(prompt: str, texto: str) -> str:
    """Simula a resposta do Ollama para a carta de exemplo."""
    return json.dumps({
        "tipo_decisao": "indeferimento",
        "beneficio": "BPC/LOAS",
        "motivos": ["renda per capita familiar superior a 1/4 do salário mínimo"],
        "data_carta": "2026-11-15",
        "numero_beneficio": "123.456.789-0",
        "texto_motivo_literal": "não ter sido constatada a condição de miserabilidade",
    })


def teste_extracao():
    carta = extrair_campos(CARTA_EXEMPLO, llm=llm_mock)
    assert carta.tipo_decisao == "indeferimento"
    assert carta.beneficio == "BPC/LOAS"
    assert carta.numero_beneficio == "123.456.789-0"
    assert carta.motivos, "motivos não podem ser vazios"
    print("OK  extracao: campos extraídos e validados")


def teste_extracao_json_sujo():
    sujo = 'Aqui está: {"tipo_decisao": "exigencia"} obrigado'
    assert _extrair_json(sujo)["tipo_decisao"] == "exigencia"
    print("OK  extracao: JSON embutido em texto é isolado")


def teste_tipo_invalido():
    carta = _validar({"tipo_decisao": "revogacao_total"})
    assert carta.tipo_decisao == "outro"
    print("OK  extracao: tipo fora do enum cai em 'outro'")


def teste_checar_citacoes():
    trechos = [{"lei": "Lei 8.742/1993", "artigo": "art. 20, § 3º", "texto": "..."}]
    boa = "O INSS negou com base na Lei 8.742/93, art. 20."
    ruim = "Conforme a Lei 9.999/00, art. 1, você tem direito."
    assert checar_citacoes(boa, trechos)["ok"] is True
    r = checar_citacoes(ruim, trechos)
    assert r["ok"] is False and r["citacoes_sem_respaldo"]
    print("OK  rag: citações com e sem respaldo detectadas")


if __name__ == "__main__":
    teste_extracao()
    teste_extracao_json_sujo()
    teste_tipo_invalido()
    teste_checar_citacoes()
    print("\nTodos os testes passaram.")
