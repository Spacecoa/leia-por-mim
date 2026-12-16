# Corpus legal (curado e versionado)

Baixar SOMENTE de fontes oficiais. Para cada arquivo, registrar em `manifest.csv`:
nome, fonte (URL), data de download, hash SHA-256.

## Documentos da v1

- Lei 8.213/1991 (Planos de Benefícios da Previdência Social) — planalto.gov.br
- Lei 8.742/1993 (LOAS — BPC) — planalto.gov.br
- Decreto 3.048/1999 (Regulamento da Previdência) — planalto.gov.br
- IN 128/2022 (INSS) — gov.br/inss
- Manuais de benefícios do INSS — gov.br/inss

## Chunking

Um chunk = um artigo/inciso, com metadados: {lei, artigo, data_versao, hash}.
Nunca rastrear a web automaticamente: o corpus é curado à mão (tripla verificação, camada 1).

## Atualização

Rodar `scripts/ingerir_corpus.py` quando uma norma for alterada; manter histórico de versões.
