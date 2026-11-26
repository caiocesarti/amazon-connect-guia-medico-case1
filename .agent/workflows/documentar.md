---
description: Atualiza documentação relevante (README, guias em docs/, comentários técnicos ou changelog) refletindo as últimas mudanças sem alterar a lógica do código.
---

# Workflow `/documentar`

Objetivo: sincronizar a documentação com as mudanças mais recentes do repositório **sem alterar nenhuma lógica executável de código**.

// turbo
1. Identificar as alterações recentes no working tree e nos últimos commits:
   ```bash
   git status -s
   git diff --stat
   git log -n 5 --oneline
   ```

2. Ler os arquivos alterados (ou mencionados com `@`) e identificar quais documentos exigem atualização:
   - `README.md` (visão geral, contagens reais de testes/médicos, quickstart e índice de docs).
   - `lambda/guia-medico-fulfillment/README.md` (arquitetura de módulos, variáveis de ambiente, testes e passos no console AWS).
   - Documentação técnica em `docs/` (`01-arquitetura.md`, `02-passo-a-passo.md`, `03-testes-e-evidencias.md`, `lex-passo-a-passo.md`, `landing-hospedagem.md`) ou `CHANGELOG.md` (caso exista).
   - Docstrings e comentários técnicos pontuais nos módulos impactados.

3. Atualizar somente os trechos de documentação necessários seguindo `.agent/rules/padroes-projeto.md` e `.agent/rules/projeto.md`:
   - Manter toda a redação em **português do Brasil**, fiel aos comandos reais, nomes de recursos AWS, atributos `gm_*` e números verificados.
   - Usar exclusivamente dados simulados e placeholders (`<ACCOUNT_ID>`, `<REGION>`, `<INSTANCE_ID>`, `<BUCKET_NAME>`, `<WIDGET_ID>`).
   - **Restrição estrita:** não modificar lógica de código, assinaturas de funções, contratos JSON executáveis ou testes.

// turbo
4. Validar ausência de segredos e confirmar que apenas documentação/comentários foram alterados:
   ```bash
   python scripts/verificar_segredos.py
   git diff --stat
   ```

5. Apresentar um resumo objetivo dos arquivos de documentação atualizados e confirmar que nenhuma lógica de código foi alterada.
