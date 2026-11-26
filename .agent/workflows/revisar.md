---
description: Realiza code review rigoroso do git diff atual focado em bugs, segurança, performance, tipagem e aderência a .agent/rules/padroes-projeto.md, classificado por severidade.
---

# Workflow `/revisar`

Objetivo: auditar rigorosamente as alterações atuais sem modificar arquivos automaticamente, listando achados por severidade.

// turbo
1. Coletar o estado do repositório e o diff atual (alterações staged e unstaged):
   ```bash
   git status -s
   git diff
   git diff --cached
   ```
   *(Se não houver diff local, revisar os arquivos mencionados com `@` ou o último commit via `git show`.)*

2. Ler `.agent/rules/padroes-projeto.md`, `.agent/rules/projeto.md` e o contexto completo dos arquivos modificados no diff.

// turbo
3. Executar a varredura automatizada de segredos e IDs AWS para apoiar a revisão de segurança:
   ```bash
   python scripts/verificar_segredos.py
   ```

4. Revisar o diff criteriosamente nos 5 eixos obrigatórios:
   - **Bugs e regressões:** máquina de estados `gm_etapa`, busca/agendamento, comportamento **Chat vs. Voz** (acessibilidade para idosos), casos de borda e sincronia entre `data/guia-medico.json`, `data/q-in-connect/*.txt` e `landing/app.js`.
   - **Segurança:** política Zero-Leak (placeholders AWS), proteção de arquivos sensíveis (`.env`, `landing/widget-snippet.local.html`, `landing/connect-widget-loader.js`), integridade de `guardrails.py`, menor privilégio IAM (sem `*` em `Resource`), CSP em `vercel.json` e prevenção de XSS em `landing/app.js`.
   - **Performance e FinOps:** cache `_DATASET_CACHE` na Lambda, limites de sessão/mensagens (`MAX_SESSION_TURNS` e proteção do widget) e eficiência serverless.
   - **Tipagem e contratos:** type hints Python 3.12 (`str | None`, `dict[str, Any]`), contratos JSON de Lex V2/Connect e atributos `gm_*`.
   - **Aderência às regras:** conformidade com `.agent/rules/padroes-projeto.md` e `.agent/rules/projeto.md` (idioma `pt-BR`, dados 100% simulados, nomenclatura e cobertura de testes).

5. Emitir o relatório de code review agrupado por severidade (**Crítico**, **Alto**, **Médio**, **Baixo / Sugestão**), contendo para cada achado: arquivo, linha aproximada, causa/impacto e correção recomendada. **Não editar arquivos automaticamente** sem solicitação do usuário.
