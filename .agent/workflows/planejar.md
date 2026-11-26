---
description: Analisa arquivos mencionados com @ ou um requisito, mapeia impactos no repositório e gera um plano de implementação detalhado sem editar código.
---

# Workflow `/planejar`

Objetivo: mapear impactos, riscos e estratégia de implementação antes de editar qualquer arquivo. **Não edite código nem execute comandos mutáveis durante este workflow.**

// turbo
1. Consultar o estado atual do repositório apenas para contexto:
   ```bash
   git status -s
   ```

2. Ler os arquivos mencionados com `@` (ou localizar os arquivos relacionados ao requisito informado) e revisar `.agent/rules/padroes-projeto.md`, `.agent/rules/projeto.md` e as skills relevantes em `.agent/skills/`.

3. Mapear impactos diretos e indiretos no projeto:
   - **Lambda (`lambda/guia-medico-fulfillment/`):** `handler.py`, funções puras (`busca.py`, `agendamento.py`, `interpretacao.py`, `guardrails.py`, `respostas.py`), atributos `gm_*` e testes em `tests/`.
   - **Dataset & Base de Conhecimento:** sincronia entre `data/guia-medico.json`, `data/q-in-connect/*.txt` e `CORPO_CLINICO` em `landing/app.js`.
   - **Contratos AWS & Segurança Web:** `connect/flows/*.json`, `lex/*.json`, `lambda/guia-medico-fulfillment/iam-policy.example.json` e `vercel.json` (CSP/headers).
   - **Scripts & Documentação:** utilitários em `scripts/`, `README.md` e guias em `docs/`.

4. Avaliar riscos técnicos e de conformidade:
   - Política Zero-Leak (placeholders AWS e proteção de `.env`, `landing/widget-snippet.local.html` e `landing/connect-widget-loader.js`).
   - Compatibilidade entre canais **Chat** e **Voz** (acessibilidade para público idoso) e integridade dos guardrails clínicos.
   - Impacto em custos AWS / FinOps e compatibilidade com o pipeline `.github/workflows/ci.yml`.

5. Apresentar um plano de implementação estruturado contendo:
   - Resumo do objetivo e escopo.
   - Lista exata de arquivos a criar, alterar ou remover.
   - Etapas técnicas ordenadas, trade-offs e riscos mapeados.
   - Plano de verificação com os comandos reais do repositório (`verificar_segredos.py`, `validar_dataset.py`, validação JSON/sintaxe e `pytest`).

6. Aguardar aprovação explícita do usuário antes de executar qualquer alteração no código.
