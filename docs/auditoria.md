# Protocolo de auditoria (tripla verificação)

Toda resposta enviada ao usuário passa por três camadas:

1. **Corpus curado** — só normas de fontes oficiais, com hash e data (ver corpus/README.md).
2. **RAG restrito** — o gerador só pode afirmar o que estiver nos trechos recuperados;
   toda afirmação jurídica sai com citação (Lei/art.).
3. **Checagem de citações** — segundo passe verifica se cada citação consta no contexto;
   sem respaldo, a frase é removida ou sinalizada.

## Auditoria humana do piloto

- Amostra: 100% das respostas nas 2 primeiras semanas; depois, amostra aleatória de 20%.
- Auditor: 1 advogado(a) voluntário(a).
- Métricas: classificação correta ≥ 80%; explicações sem erro factual ≥ 90%.
- Todo erro factual vira issue no repositório com a carta anonimizada anexa.

## LGPD

- Não armazenar imagem/PDF após OCR (apagar o arquivo).
- Retenção de dados pessoais: 30 dias, depois anonimizar.
- Consentimento explícito no primeiro contato.
