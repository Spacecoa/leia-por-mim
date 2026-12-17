# Privacidade e LGPD — Leia por Mim

Este bot trata **dados sensíveis** (a carta do INSS pode falar de saúde).
Por isso a Lei Geral de Proteção de Dados (Lei 13.709/2018) manda um cuidado
extra. Este guia tem 4 partes: o aviso pronto, o consentimento, o checklist
e o registro das operações (ROPA).

## 1. Aviso de privacidade — pronto para colar no bot

> Eu sou o Leia por Mim, um robô de informação mantido por [NOME DO COLETIVO].
> Antes de ler sua carta, peço sua autorização. Eu uso o documento SÓ para te
> explicar a decisão do INSS. A foto/PDF é apagada logo depois da leitura.
> Guardo por até 30 dias apenas um registro do atendimento, sem seu nome e
> com seu telefone em código. Você pode responder MEUS DADOS para ver o que
> eu guardo, ou APAGAR para eu apagar tudo. Eu dou informação, não
> aconselhamento jurídico. Dúvidas sobre seus dados: [E-MAIL DO COLETIVO].

## 2. Fluxo de consentimento (como funciona no código)

```
Pessoa manda FOTO/PDF da carta
        │
        ▼
Já autorizou antes? ──── NÃO ──► bot pede: "responda SIM, AUTORIZO"
        │                          (a mídia é descartada, nem é salva)
       SIM                         │
        │                          ▼
        │               pessoa responde SIM, AUTORIZO
        │                          │
        │                          ▼
        │               consentimento gravado no banco
        │               (código do telefone + data, nada mais)
        │                          │
        ▼◄─────────────────────────┘
bot lê a carta, explica e APAGA a mídia
```

- Sem banco de dados no ar, o bot **não processa documento** (preferimos
  recusar a processar sem comprovar autorização — é o chamado *fail-closed*).
- Revogar é fácil: **APAGAR** remove os registros **e** a autorização.

## 3. Checklist LGPD de implantação

Antes de abrir o bot para o público, confira:

- [ ] `.env` com `AUDIT_HMAC_KEY` longa e secreta (protege o código do telefone)
- [ ] `.env` com `WEBHOOK_TOKEN` (ninguém finge ser o WhatsApp)
- [ ] Senhas do Postgres e da Evolution API trocadas (nada de "troque-me")
- [ ] Aviso de privacidade (item 1) na primeira mensagem do bot
- [ ] E-mail de contato do encarregado de dados divulgado no aviso
- [ ] Servidor com HTTPS (certbot + nginx) — nada de tráfego aberto
- [ ] Backup do Postgres criptografado
- [ ] Rotina de apagamento: registros com mais de 30 dias são removidos
      (o campo `RETENTION_DAYS` existe no `.env`; rode a limpeza no cron)
- [ ] Plano de incidente escrito: se vazar dado, quem avisa a ANPD e as
      pessoas, em que prazo
- [ ] Menores de idade (pensão por morte, BPC): só com autorização de um
      responsável — oriente no atendimento humano

Coletivos pequenos podem ter obrigações simplificadas pela ANPD
(Resolução CD/ANPD nº 2/2022) — mas consentimento para dado sensível e
segurança continuam obrigatórios.

## 4. ROPA — registro das operações (uma página)

| Campo | Resposta |
|---|---|
| Quem responde (controlador) | [Nome do coletivo/associação que opera o bot] |
| Contato do encarregado | [e-mail] |
| O que se coleta | Foto/PDF da carta do INSS; número de telefone; texto das mensagens |
| Dado sensível? | Sim — possível dado de saúde na carta |
| Para quê | Explicar a decisão do INSS e gerar minuta de recurso |
| Base legal | Consentimento específico (art. 11, I) |
| Onde fica | Servidor do coletivo: Postgres (registros), Qdrant (só leis, públicas) |
| Compartilha com alguém? | Não. A IA roda localmente; nada vai para nuvem |
| Quanto tempo | Mídia: apagada após a leitura. Registros: até 30 dias |
| Como protege | Telefone em HMAC, webhook com token, mídia apagada, acesso restrito |
| Direitos da pessoa | Comandos MEUS DADOS e APAGAR no próprio WhatsApp |
| Incidente | [Quem avisa, prazo, canal — preencher] |
