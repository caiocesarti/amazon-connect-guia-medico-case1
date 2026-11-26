---
trigger: always_on
description: Padrões técnicos, stack real, organização de pastas, segurança Zero-Leak e regra obrigatória de verificação do projeto Guia Médico Amazon Connect.
---

# Padrões Técnicos do Projeto — Guia Médico Amazon Connect

> Complementa `.agent/rules/projeto.md` (regras de domínio do Case 1). Ambos os arquivos devem ser seguidos em conjunto.

---

## 1. Stack Identificada e Versões Principais

- **Backend Serverless & Scripts:** **Python 3.12** (runtime da AWS Lambda `guia-medico-fulfillment` e pipeline CI em `.github/workflows/ci.yml`).
  - Sem `requirements.txt` nem `pyproject.toml`: utiliza exclusivamente a biblioteca padrão do Python + `boto3` fornecido pelo runtime AWS Lambda (com fallback local automático para `data/guia-medico.json` quando `DATA_BUCKET` está ausente ou usa placeholder `<...>`).
- **Testes Automatizados:** **Pytest** (`python -m pytest lambda/guia-medico-fulfillment/tests -v`, suíte com 78 testes unitários em 4 módulos).
- **Frontend (Landing Page):** **HTML5**, **CSS3** e **JavaScript Vanilla ES6+** (`landing/index.html`, `landing/styles.css`, `landing/app.js` em IIFE `'use strict'`), sem bundler, framework JS ou `package.json`.
- **Hospedagem & Segurança Web:** **Vercel** (`vercel.json` v2) com `outputDirectory: "landing"`, `buildCommand: "python3 scripts/injetar_widget.py"`, `cleanUrls: true` e cabeçalhos CSP/HSTS/Permissions-Policy estritos.
- **Serviços AWS e Contratos Declarativos:**
  - **Amazon Connect:** Contact Flows em `connect/flows/*.json`.
  - **Amazon Lex V2 (`pt_BR`, voz neural `Camila`):** `lex/bot-export.json`, `lex/slot-types.json`, `lex/intents.md` e `lex/GuiaMedicoBot-LexV2-Import.zip`.
  - **Amazon S3 & Q in Connect:** `data/guia-medico.json` e documentos derivados `data/q-in-connect/*.txt`.
  - **IAM:** política de menor privilégio em `lambda/guia-medico-fulfillment/iam-policy.example.json`.
- **CI/CD:** **GitHub Actions** (`.github/workflows/ci.yml`).
- **Linter / Type-check:** Não há linter nem type-checker externo configurado (`ruff`, `flake8`, `mypy`, `eslint` ausentes). Utilize type hints nativos do Python 3.12 (`str | None`, `dict[str, Any]`, `list[str]`) e as validações sintáticas nativas (`python -m compileall` e `node --check`).

---

## 2. Arquitetura, Organização de Pastas e Nomenclatura

### Estrutura de Pastas
- `connect/flows/`: exports JSON sanitizados dos Contact Flows (`GM-Entrada-Principal.json`, `GM-Transbordo-N1.json`, `GM-Erro-Generico.json`).
- `data/`: fonte única simulada `guia-medico.json` e base derivada `q-in-connect/*.txt` (gerada via `scripts/gerar_q_in_connect.py`).
- `docs/`: documentação técnica (`01-arquitetura.md`, `02-passo-a-passo.md`, `03-testes-e-evidencias.md`, `lex-passo-a-passo.md`, `landing-hospedagem.md`) e evidências numeradas em `docs/img/` (`01-*.png`..`06-*.png`).
- `lambda/guia-medico-fulfillment/`:
  - `handler.py`: ponto de entrada (`lambda_handler`), cache em memória `_DATASET_CACHE` e máquina de estados conversacional (`gm_etapa`).
  - Módulos puros sem dependência direta da AWS: `busca.py`, `agendamento.py`, `interpretacao.py`, `guardrails.py`, `respostas.py`.
  - `tests/`: testes unitários (`test_busca.py`, `test_agendamento.py`, `test_fluxo_conversa.py`, `test_guardrails.py`) e payloads em `tests/eventos/`.
- `landing/`: portal estático acessível (`index.html`, `styles.css`, `app.js`, `assets/`, `widget-snippet.example.html`). Ao alterar médicos em `data/guia-medico.json`, mantenha `CORPO_CLINICO` em `landing/app.js` e os arquivos em `data/q-in-connect/` sincronizados.
- `lex/`: contratos JSON, documentação de intenções e pacote ZIP (`scripts/gerar_lex_import_zip.py`).
- `scripts/`: scripts multiplataforma em Python (e equivalentes `.sh`) de segurança, validação, geração e sanitização.

### Convenções de Nomenclatura e Estilo
- **Recursos AWS:** `GM-*` para Contact Flows, `Fila-N1-GuiaMedico`, `GuiaMedicoBot`, `guia-medico-fulfillment`, `Widget-GuiaMedico`.
- **Atributos de contato/sessão:** sempre com prefixo `gm_*` (`gm_canal`, `gm_origem`, `gm_intencao`, `gm_especialidade`, `gm_cidade`, `gm_profissional_id`, `gm_data`, `gm_horario`, `gm_protocolo`, `gm_etapa`, `gm_resumo`, `gm_motivo_transbordo`).
- **Identificadores de domínio:** médicos `esp-NNN`, protocolos simulados `GM-AAAAMMDD-XXXX`, campos normalizados `*_norm` em minúsculas sem acento.
- **Python:** arquivos e funções em `snake_case`, constantes em `UPPER_SNAKE_CASE`, type hints Python 3.12 e funções puras isoladas do IO AWS.
- **Idioma:** comunicação, documentação e textos ao beneficiário em **português do Brasil** (no canal de voz, priorizar frases curtas, confirmação e saída para atendente humano).
- **Commits:** Conventional Commits (`feat:`, `fix:`, `docs:`, `chore:`, `test:`), pequenos e focados por etapa; nunca commitar sem solicitação explícita.

---

## 3. Boas Práticas de Segurança

- **Política Zero-Leak:** nunca expor em arquivos versionados chaves AWS (`AKIA*`/`ASIA*`), ARNs reais, Account IDs (12 dígitos), tokens da Vercel (`vcp_*`), domínios CloudFront reais, `snippetId` do Amazon Connect ou e-mails pessoais. Usar exclusivamente placeholders (`<ACCOUNT_ID>`, `<REGION>`, `<INSTANCE_ID>`, `<BUCKET_NAME>`, `<WIDGET_ID>`, `<CLOUDFRONT_DISTRIBUTION_DOMAIN>`).
- **Arquivos sensíveis protegidos (`.gitignore`):** nunca versionar nem copiar conteúdo de `.env`, `.env.*` (exceto `.env.example`), `landing/widget-snippet.local.html`, `landing/connect-widget-loader.js`, `landing/index.built.html`, `*.raw.json`, `*.pem`, `*.key` ou `.aws/`.
- **Cuidado com `scripts/injetar_widget.py`:** quando `landing/widget-snippet.local.html` existe localmente, esse script substitui o placeholder em `landing/index.html` e gera `landing/connect-widget-loader.js`. Nunca commitar `landing/index.html` alterado (restaurar com `git checkout -- landing/index.html`).
- **Exports AWS:** sempre sanitizar exports do Connect/Lex com `python scripts/sanitizar_exports.py` antes de versionar.
- **Validação de entradas e guardrails:** validar slots do Lex contra o texto real do usuário (`validar_slot_contra_texto`), preservar todas as camadas de `guardrails.py` (SAMU 192 / emergência, bloqueio de automedicação, anti-injeção, fora da rede) e evitar XSS ao manipular DOM em `landing/app.js`.
- **Dados e privilégios:** somente dados 100% simulados (zero PII/PHI), políticas IAM sem `*` em `Resource` e CSP estrito em `vercel.json` (sem `'unsafe-inline'` em `script-src`).

---

## 4. Regra de Verificação Obrigatória

Antes de concluir qualquer tarefa que modifique código, dataset, scripts ou contratos JSON, valide as alterações executando os comandos reais do repositório (espelhando `.github/workflows/ci.yml`):

1. **Auditoria Zero-Leak:**
   ```bash
   python scripts/verificar_segredos.py
   ```
2. **Integridade do dataset simulado:**
   ```bash
   python scripts/validar_dataset.py
   ```
3. **Validação de sintaxe dos 8 contratos JSON críticos:**
   ```bash
   python -c "import json, pathlib; arqs = ['data/guia-medico.json', 'lex/slot-types.json', 'lex/bot-export.json', 'connect/flows/GM-Entrada-Principal.json', 'connect/flows/GM-Transbordo-N1.json', 'connect/flows/GM-Erro-Generico.json', 'lambda/guia-medico-fulfillment/iam-policy.example.json', 'vercel.json']; [json.loads(pathlib.Path(a).read_text(encoding='utf-8')) for a in arqs]; print(f'[OK] {len(arqs)} JSONs validos')"
   ```
4. **Checagem sintática Python e JavaScript:**
   ```bash
   python -m compileall -q lambda/guia-medico-fulfillment scripts
   node --check landing/app.js
   ```
   *(Execute `node --check` quando `node` estiver disponível no ambiente.)*
5. **Testes unitários da Lambda:**
   ```bash
   python -m pytest lambda/guia-medico-fulfillment/tests -v
   ```

> **Proibido:** nunca mascarar, pular (`skip`) ou enfraquecer testes válidos, nem desabilitar verificações de segredos para forçar aprovação. Corrija sempre a causa raiz.
