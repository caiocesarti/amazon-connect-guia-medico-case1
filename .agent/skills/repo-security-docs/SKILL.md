---
name: repo-security-docs
description: Use ao preparar o repositório para compartilhar no GitHub: estrutura de pastas, README, .gitignore, .env.example, varredura de segredos e IDs de conta, convenção de commits e documentação com evidências numeradas.
---

# Repositório, segurança e documentação

## Estrutura
```
guia-medico-connect/
├── README.md
├── docs/ (01-arquitetura.md, 02-passo-a-passo.md, 03-testes-e-evidencias.md, img/)
├── data/
├── lex/
├── connect/flows/
├── lambda/
├── landing/
├── scripts/
├── infra/            # opcional (SAM ou CDK)
├── .env.example
└── .gitignore
```

## README
Deve conter: resumo do case, diagrama da arquitetura, tabela dos entregáveis com status (feito, em andamento, pendente), pré-requisitos (conta AWS, região, serviços habilitados), como reproduzir, como testar, custos e **como desligar os recursos**, aviso de dados fictícios, créditos.

## .gitignore mínimo
`.env`, `.env.*` (exceto `.env.example`), `*.pem`, `.aws/`, `node_modules/`, `__pycache__/`, `.pytest_cache/`, `landing/widget-snippet.local.html`, `*.zip`, `.DS_Store`

## Varredura antes de cada commit
Procurar e remover: IDs de conta de 12 dígitos, ARNs reais (`arn:aws:`), `AKIA`/`ASIA` (chaves), IDs de instância Connect, IDs de widget, URLs de CloudFront reais se o repositório for público, e e-mails pessoais. Substituir por placeholders `<ACCOUNT_ID>`, `<REGION>`, `<INSTANCE_ID>`, `<WIDGET_ID>`.
Criar `scripts/verificar-segredos.sh` com `grep` para esses padrões e rodar antes de commitar.

## Exports do Connect e do Lex
Os exports de flows e bots costumam conter ARNs com ID de conta. Sanitizar antes de commitar (script de substituição) e conferir o resultado.

## Commits
Padrão: `feat:`, `fix:`, `docs:`, `chore:`, `test:`. Um commit por etapa lógica. Branch por etapa (`feat/lex-bot`, `feat/landing`, `feat/lambda`).

## Evidências
Prints em `docs/img/` numerados e com nome descritivo (`01-instancia-connect.png`, `02-bot-lex-intents.png`). Em `docs/03-testes-e-evidencias.md`, uma tabela: cenário, canal, resultado esperado, resultado obtido, print. Cenários obrigatórios: chat cardiologista, voz ortopedista idoso, transbordo com contexto, dashboard.
