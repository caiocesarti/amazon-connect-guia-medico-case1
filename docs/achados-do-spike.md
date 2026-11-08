# Achados do Spike (Proposta v0) — Guia Médico via Amazon Connect

Este documento registra, etapa por etapa, o aprendizado prático durante a construção do **spike (prova de conceito)** na conta AWS inicial antes de distribuir as tarefas entre as **8 pessoas do grupo**.

O objetivo é economizar tempo da equipe: documentar o que já foi validado, quais "pegadinhas" da AWS apareceram e o que recomendamos manter ou alterar na versão final do grupo.

---

## Etapa 1 — Estrutura do Repositório, Governança (8 Frentes) e Segurança

### O que funcionou
- **Contratos de integração definidos antes do código:** travar desde a Etapa 1 os nomes das intenções do Lex (`ConsultarEspecialidade`, `BuscarPorLocalidade`, `AgendarConsulta`, `AtendenteHumano`), slots (`especialidade`, `cidade`, `profissional_id`, `data`, `horario`), schema do JSON e atributos de contato (`gm_canal`, `gm_intencao`, `gm_especialidade`, `gm_cidade`, `gm_resumo`, `gm_motivo_transbordo`) permite que as 8 pessoas trabalhem em paralelo sem bloqueio cruzado.
- **Barreira automatizada contra vazamento de segredos (`scripts/verificar-segredos.sh`):** como exports do Amazon Connect e do Lex V2 incluem automaticamente ARNs com ID de conta de 12 dígitos, ter um script simples em Bash + `grep` evita commits acidentais no GitHub público do grupo.
- **Isolamento do snippet do widget:** separar `landing/widget-snippet.example.html` (versionado com placeholders) de `landing/widget-snippet.local.html` (no `.gitignore`) resolve o risco de vazar `widgetId` e `instanceId` reais.

### O que travou / Pegadinhas identificadas para atenção nas próximas etapas
1. **Disponibilidade Regional do Amazon Q in Connect + Lex V2 `pt_BR`:**
   - Nem todas as regiões AWS suportam simultaneamente Amazon Connect, Amazon Lex V2 com locale `pt_BR` e Amazon Q in Connect (Wisdom).
   - **Recomendação para o grupo:** padronizar os testes na região `us-east-1` (N. Virginia) ou validar a matriz regional antes de provisionar a instância definitiva na Frente 1.
2. **Custo diário de número de telefone (DID) no Amazon Connect:**
   - Mesmo sem realizar chamadas, manter um número DID alocado (*Claimed*) na instância do Connect gera cobrança diária contínua.
   - **Recomendação para o grupo:** reclamar o número apenas durante as sessões de teste de voz e liberá-lo (*Release*) ao encerrar, ou concentrar os testes de voz em um único dia/conta.
3. **Exports JSON do Connect e do Lex sujos com ARNs:**
   - Ao exportar um Contact Flow pelo console do Connect, todo bloco que referencia fila, bot Lex ou Lambda traz o ARN completo com os 12 dígitos da conta. O arquivo **precisa** ser sanitizado antes do `git add`.

### O que mudaríamos / Recomendação para a versão final do grupo
- Se o grupo quiser automatizar ainda mais a segurança, o integrante da **Frente 8** pode configurar o `scripts/verificar-segredos.sh` como um *pre-commit hook* local (`.git/hooks/pre-commit`) ou um workflow simples do GitHub Actions.

---

## Etapa 2 — Dataset Simulado e Derivados para Q in Connect

### O que funcionou
- **Campos normalizados (`especialidade_norm` e `cidade_norm`):** manter no JSON tanto o nome formatado para exibição (`São Paulo`, `Clínica Geral`) quanto a chave normalizada sem acentos (`sao paulo`, `clinica geral`) simplifica drasticamente o código da Lambda e evita falhas de *matching* por acentuação vinda do Lex V2.
- **Casos de borda embutidos no dataset:** ter cidades sem determinadas especialidades (ex.: Lauro de Freitas sem Dermatologia; Salvador sem Oftalmologia) e cidades com profissional único (ex.: Carapicuíba com 1 cardiologista) permite testar os cenários de exceção e transbordo sem precisar alterar código.
- **Geração automatizada para Q in Connect (`scripts/gerar_q_in_connect.py`):** gerar os arquivos `.txt` em linguagem natural diretamente a partir do `data/guia-medico.json` garante que a base do Amazon Q in Connect e a Lambda nunca fiquem dessincronizadas.

### O que travou / Pegadinhas identificadas
- **Encoding padrão no Windows (`cp1252`):** ao rodar scripts Python no terminal PowerShell do Windows, caracteres Unicode no `stdout` podem gerar `UnicodeEncodeError`. Adicionamos `sys.stdout.reconfigure(encoding="utf-8")` em todos os scripts Python (`validar_dataset.py`, `gerar_q_in_connect.py`, `verificar_segredos.py`) para garantir compatibilidade multiplataforma (Windows/Linux/macOS).

---

## Etapa 3 — Especificação do Bot Amazon Lex V2 (`pt_BR`)

### O que funcionou
- **Resolução `TOP_RESOLUTION` nos Custom Slots (`Especialidade` e `Cidade`):** quando o beneficiário idoso diz *"quero médico do coração"* ou *"estou com dor no joelho"*, o próprio Lex V2 já resolve o valor canônico (`resolvedValue = "cardiologia"` ou `"ortopedia"`) antes de entregar o evento para a Lambda.
- **Confirmação nativa do Lex V2 na intenção `AgendarConsulta`:** configurar o `intentConfirmationSetting` diretamente na intenção garante que o bot peça o *"Sim"* explícito do beneficiário antes de invocar o código de agendamento, reduzindo agendamentos acidentais na voz.
- **Intenção dedicada `AtendenteHumano`:** separar o pedido explícito de atendente do `FallbackIntent` permite diferenciar nas métricas e nos atributos do contato se o transbordo ocorreu por escolha do cliente (`gm_motivo_transbordo = "pedido_humano"`) ou por dificuldade de compreensão (`gm_motivo_transbordo = "nao_entendido"`).

---

## Etapa 4 — Lambda de Fulfillment (Python 3.12) e Testes

### O que funcionou
- **Fallback automático para o JSON local em ambiente de teste:** quando `DATA_BUCKET` não está definida ou contém o placeholder `<BUCKET_NAME>`, o `handler.py` lê automaticamente `data/guia-medico.json` do repositório, permitindo rodar os 15 testes do `pytest` localmente em `0.16s` sem depender de credenciais AWS.
- **Busca tolerante a ID ou nome do médico na voz:** no módulo `agendamento.py`, permitir que `profissional_id` resolva tanto `"esp-001"` / `"001"` quanto parte do nome (`"Mariana Rios"`) evita que o idoso precise decorar códigos alfanuméricos durante a chamada telefônica.
- **Diferenciação automática entre `VOICE` e `CHAT`:** ler `sessionAttributes.gm_canal` (ou `event.inputMode == "Speech"`) permite que a mesma Lambda devolva uma lista numerada no chat e frases pausadas com horários por extenso (*"8 horas e 30 minutos"*) na voz.

---

## Etapa 5 — Landing Page Acessível e Widget do Connect

### O que funcionou
- **Deploy na Vercel com `vercel.json` (`outputDirectory: "landing"`):** fornece HTTPS imediato, Security Headers Grade A+ e domínio `.vercel.app` pronto para ser cadastrado na lista de *Allowed Domains* do Communications Widget no Amazon Connect, conforme documentado em `docs/landing-hospedagem.md`.
- **Diretório interativo embarcado + Assistente Preview:** mesmo antes de injetar o snippet real do Connect, a página já permite filtrar os 30 médicos simulados por especialidade/cidade e testar a jornada conversacional em um modal acessível, e quando o snippet real do Connect é injetado via `python scripts/injetar_widget.py`, o botão aciona nativamente o widget da AWS.
- **Acessibilidade para idosos nativa no topo:** barra com ajuste de fonte (`A-`, `A`, `A+` a partir de `18px`) e alternância de alto contraste (`Modo Escuro` / `Modo Claro`) melhora significativamente a leitura e garante nota > 90 no Lighthouse.

---

## Etapa 6 — Contact Flows, Transbordo N1, Dashboard e Evidências

### O que funcionou
- **Ordem de Implantação Bottom-Up no Console (`docs/02-passo-a-passo.md`):** criar S3 -> Lambda -> Lex V2 -> Q in Connect -> Fila N1 -> Flows (`GM-Erro-Generico` -> `GM-Transbordo-N1` -> `GM-Entrada-Principal`) -> Vercel + Widget elimina 100% do retrabalho de editar recursos incompletos no console.
- **Sincronização explícita de `$.Lex.SessionAttributes.gm_*` para `ContactAttributes` antes da transferência:** no Amazon Connect, os atributos devolvidos pela Lambda na sessão do Lex V2 precisam ser copiados em um bloco *Set contact attributes* antes do *Transfer to queue* para que apareçam de forma persistente nos detalhes do contato e no CCP do Agente N1.
- **Sanitização automatizada de exports (`scripts/sanitizar_exports.py`):** permite limpar instantaneamente qualquer export JSON de Contact Flow ou Bot Lex antes do commit, mantendo o repositório certificado pelo `verificar_segredos.py`.
