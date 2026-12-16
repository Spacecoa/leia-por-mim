# Leia por Mim

Traduz documentos do Estado (começando por cartas do INSS) para linguagem simples, via WhatsApp, com IA 100% open source. Informa prazos, próximos passos e gera minuta de recurso administrativo. Projeto do ecossistema COLOSSO — emancipação popular pela tecnologia.

## Princípios

- Tudo open source (AGPL-3.0), modelos open weights, dados públicos
- Toda afirmação jurídica sai com citação verificável (RAG + checagem de citações)
- Custo marginal próximo de zero; roda em uma VPS modesta
- Informação, não aconselhamento jurídico — sempre encaminhar à Defensoria quando o caso foge do padrão

## Stack

| Camada | Componente |
|---|---|
| WhatsApp | Evolution API |
| Backend | Python 3.12, FastAPI, Celery, Redis |
| OCR | PaddleOCR (PT) |
| Áudio | Whisper.cpp |
| LLM | Qwen2.5-14B-Instruct Q4 via Ollama |
| Vetor | Qdrant |
| Dados | PostgreSQL 16 |

## Subir local

```bash
cp .env.example .env   # preencher variáveis
docker compose up -d
# baixar o modelo
docker exec -it ollama ollama pull qwen2.5:14b-instruct-q4_K_M
```

## Estrutura

- `backend/app/main.py` — API e webhook do WhatsApp
- `backend/app/pipeline/` — OCR, extração, RAG, explicação, minuta
- `prompts/` — prompts versionados (alteração de prompt = commit)
- `corpus/` — base legal curada e versionada (ver corpus/README.md)
- `docs/auditoria.md` — protocolo de tripla verificação
- `scripts/` — ingestão do corpus e utilitários

## Roadmap do piloto

1. Semana 1: infra + echo no WhatsApp
2. Semana 2: OCR + extração em 30–50 cartas anonimizadas
3. Semana 3: RAG + explicação citável
4. Semana 4: minuta de recurso
5. Semanas 5–6: piloto fechado com grupo real + auditoria
