"""Gera o PDF simulacro de carta do INSS (fixture de testes de integração).

O PDF não é versionado (binário) — é reproduzido por este script ou
automaticamente pelo tests/test_integracao.py quando ausente.
Documento fictício, sem dados reais, baseado no formato público dos
comunicados de decisão do INSS.
"""
from pathlib import Path

TEXTO_SIMULACRO = """INSTITUTO NACIONAL DO SEGURO SOCIAL - INSS
Gerência Executiva de Atendimento - GEX EXEMPLO

COMUNICADO DE DECISÃO DE PEDIDO DE BENEFÍCIO

Protocolo: 1.234.567.890-1          Data: 02/12/2026
Segurado(a): MARIA SIMULACRO SANTOS
NIT: 1.234.56789.01-2      NB: 987.654.321-0

Prezado(a) Segurado(a),

O INSS comunica o INDEFERIMENTO do pedido de Aposentadoria por Invalidez
(Benefício por Incapacidade Permanente - B32), com fundamento no art. 42 da
Lei nº 8.213/1991, pelos seguintes motivos:

- Não foi constatada incapacidade total e permanente para o trabalho na
  perícia médica realizada em 25/11/2026;
- Ausência de documentação médica suficiente que comprove a incapacidade.

Vossa Senhoria poderá interpor recurso no prazo de 30 (trinta) dias, contados
da ciência desta decisão, perante a Junta de Recursos da Previdência Social,
ou requerer nova perícia por meio do Meu INSS (aplicativo ou central 135).

Atenciosamente,
Instituto Nacional do Seguro Social

[SIMULACRO PARA TESTES - DOCUMENTO FICTÍCIO, SEM DADOS REAIS]"""


def gerar(destino: str | None = None) -> str:
    import fitz
    destino = destino or str(
        Path(__file__).parent / "fixtures" / "carta_inss_simulacro.pdf")
    Path(destino).parent.mkdir(parents=True, exist_ok=True)
    doc = fitz.open()
    pagina = doc.new_page()
    pagina.insert_text((50, 72), TEXTO_SIMULACRO, fontsize=9.5)
    doc.save(destino)
    return destino


if __name__ == "__main__":
    print("Gerado:", gerar())
