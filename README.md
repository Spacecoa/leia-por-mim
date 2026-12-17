# Leia por Mim

**O que é:** um robô de WhatsApp que lê cartas do INSS (foto ou PDF) e explica em
linguagem simples o que o INSS decidiu, qual o prazo para contestar e o que fazer.
Se a pessoa quiser, ele monta o rascunho do recurso.

**Para quem é:** associações de aposentados, sindicatos, coletivos e qualquer
pessoa que queira rodar esse serviço na sua cidade. Código aberto (AGPL-3.0):
pode copiar, usar e melhorar — só não pode fechar.

## O que você precisa

- Um computador ou servidor (VPS) com Docker instalado
- Um número de celular só para o robô (chip comum)
- Não paga nada de API: a inteligência artificial roda na sua máquina
  (modelo aberto Qwen, via Ollama)

## Como colocar para funcionar (passo a passo)

```bash
# 1. Baixar o código
git clone https://github.com/Spacecoa/leia-por-mim.git
cd leia-por-mim

# 2. Criar o arquivo de senhas/configuração
cp .env.example .env
# Abra o .env e troque as senhas (EVOLUTION_API_KEY, POSTGRES_PASSWORD, WEBHOOK_TOKEN)

# 3. Subir tudo (WhatsApp, banco de dados, IA)
docker compose up -d

# 4. Baixar o modelo de IA (uma vez só, ~10 GB)
docker exec -it ollama ollama pull qwen2.5:14b-instruct-q4_K_M
docker exec -it ollama ollama pull bge-m3

# 5. Carregar as leis (INSS) no banco de busca
python scripts/ingerir_corpus.py

# 6. Conectar o WhatsApp do número do robô
# Abra http://SEU-SERVIDOR:8080, crie a instância "leia-por-mim" e leia o QR code

# 7. Apontar o webhook da Evolution API para http://SEU-SERVIDOR:8000/webhook
#    com o cabeçalho x-webhook-token igual ao WEBHOOK_TOKEN do seu .env

# 8. Testar
python tests/test_integracao.py
```

## Como ele protege as pessoas

- A foto da carta é **apagada** logo depois da leitura
- O número de telefone vira um código irreconhecível no registro
- Toda resposta é conferida contra a lei oficial antes de ser enviada;
  se algo não confere, um humano revisa — a resposta errada não sai
- Ele sempre avisa: é informação, não aconselhamento jurídico; e indica a
  Defensoria Pública (gratuita) quando o caso é mais complexo

## Testes

```bash
python tests/test_pipeline.py       # lógica do robô (não precisa de nada rodando)
python tests/test_orquestrador.py   # fluxo do WhatsApp
python tests/test_integracao.py     # com OCR real; com a IA de pé, testa tudo
```

Projeto do ecossistema COLOSSO. Núcleo compartilhado: github.com/Spacecoa/colosso-core
