---
description: Identifica arquivos alterados, executa as validações, checagens sintáticas e testes reais do projeto, corrige a causa raiz de falhas e revalida.
---

# Workflow `/testar`

Objetivo: validar alterações locais com todos os checks reais do repositório (espelhando `.github/workflows/ci.yml`), corrigir apenas a causa raiz de falhas e revalidar.

> **Atenção:** não execute `scripts/injetar_widget.py` na rotina padrão de testes, pois ele modifica `landing/index.html` e gera `landing/connect-widget-loader.js` quando `landing/widget-snippet.local.html` existe localmente.

// turbo
1. Identificar arquivos alterados no repositório:
   ```bash
   git status -s
   git diff --stat
   ```

// turbo
2. Executar a auditoria de segurança Zero-Leak:
   ```bash
   python scripts/verificar_segredos.py
   ```

// turbo
3. Validar integridade do dataset simulado e sintaxe dos 8 contratos JSON críticos:
   ```bash
   python scripts/validar_dataset.py
   python -c "import json, pathlib; arqs = ['data/guia-medico.json', 'lex/slot-types.json', 'lex/bot-export.json', 'connect/flows/GM-Entrada-Principal.json', 'connect/flows/GM-Transbordo-N1.json', 'connect/flows/GM-Erro-Generico.json', 'lambda/guia-medico-fulfillment/iam-policy.example.json', 'vercel.json']; [json.loads(pathlib.Path(a).read_text(encoding='utf-8')) for a in arqs]; print(f'[OK] {len(arqs)} JSONs validos')"
   ```

// turbo
4. Executar checagem sintática de Python e JavaScript (validação estática local sem linter externo):
   ```bash
   python -m compileall -q lambda/guia-medico-fulfillment scripts
   node --check landing/app.js
   ```
   *(Se `node` não estiver disponível no ambiente, registre o aviso e prossiga com as validações Python.)*

// turbo
5. Executar a suíte completa de testes unitários da Lambda:
   ```bash
   python -m pytest lambda/guia-medico-fulfillment/tests -v
   ```

6. Caso alguma etapa falhe, diagnosticar e corrigir **exclusivamente a causa raiz** no código, dataset ou contrato afetado. Nunca mascare, pule (`skip`) ou enfraqueça testes válidos, nem desative checagens de `verificar_segredos.py`.

7. Reexecutar todas as validações afetadas após a correção até aprovação completa e apresentar um resumo objetivo dos resultados (status de cada check, total de testes e correções aplicadas).
