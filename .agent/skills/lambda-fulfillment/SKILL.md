---
name: lambda-fulfillment
description: Use para criar a função AWS Lambda de fulfillment do Lex: busca de especialistas por especialidade e cidade a partir do JSON simulado, agendamento mock, respostas no formato Lex V2, testes locais e permissões IAM mínimas.
---

# Lambda de fulfillment

## Stack
Python 3.12, sem dependências externas além do boto3 (já presente no runtime). Pasta `lambda/guia-medico-fulfillment/`.

## Responsabilidades
1. Receber o evento do Lex V2 e identificar a intenção (`sessionState.intent.name`).
2. `BuscarPorLocalidade`: ler `guia-medico.json` (S3, com cache em memória entre invocações), filtrar por `especialidade_norm` e `cidade_norm`, ordenar pela próxima data disponível e devolver até 3 opções.
3. `AgendarConsulta`: validar profissional, data e horário no dataset; gerar protocolo fictício (`GM-AAAAMMDD-XXXX`); **não persistir dado pessoal**.
4. Responder no formato Lex V2 (`sessionState.dialogAction` com `Close`, `ElicitSlot` ou `Delegate`, e `messages`).
5. Em erro: logar sem dados sensíveis e devolver mensagem amigável que permita o transbordo.

## Configuração
Variáveis de ambiente: `DATA_BUCKET`, `DATA_KEY`, `LOG_LEVEL`. Nunca fixar nomes reais no código.

## IAM (menor privilégio)
- `s3:GetObject` somente no objeto `guia-medico.json` (Resource restrito ao ARN do objeto, com placeholder na documentação)
- Logs do CloudWatch pelo role básico de execução
- Nada de `*` em Resource

## Estrutura
```
lambda/guia-medico-fulfillment/
├── handler.py          # entrada
├── busca.py            # regras de busca (funções puras, fáceis de testar)
├── agendamento.py      # regras do mock
├── respostas.py        # montagem das respostas Lex V2
├── tests/
│   ├── test_busca.py
│   ├── test_agendamento.py
│   └── eventos/        # eventos de exemplo do Lex
└── README.md
```

## Testes
`pytest` local usando o JSON do repositório (sem AWS). Cobrir: busca com resultado, sem resultado, cidade com um único profissional, acentos e maiúsculas, horário inexistente, protocolo gerado.

## Permissão do Lex
Documentar a política de recurso que permite ao bot invocar a Lambda (com placeholders de conta e região).
