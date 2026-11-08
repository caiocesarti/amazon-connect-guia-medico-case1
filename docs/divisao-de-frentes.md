# Divisão de Frentes de Trabalho (Grupo de 8 Pessoas) — Proposta v0

Este documento propõe como dividir a construção, validação e documentação final do **Case 1: Guia Médico via Amazon Connect** entre os **8 integrantes do grupo**, aproveitando a base validada neste spike (proposta v0).

---

## 1. Contratos de Integração (O que todas as frentes precisam respeitar)

Para que as 8 pessoas possam trabalhar em paralelo sem que uma frente quebre a outra, estes nomes funcionam como o **contrato de interface** do projeto (caso alguém precise mudar, avise no grupo antes):

| Componente | Nome Padronizado | Onde é usado |
|---|---|---|
| **Instância Connect** | `guia-medico-<sufixo>` | Frente 1, 5, 6, 7 |
| **Fila de Atendimento** | `Fila-N1-GuiaMedico` | Frente 1, 5, 7 |
| **Contact Flows** | `GM-Entrada-Principal`, `GM-Transbordo-N1`, `GM-Erro-Generico` | Frente 5, 6, 7 |
| **Bot Amazon Lex V2** | `GuiaMedicoBot` (Locale: `pt_BR`) | Frente 3, 4, 5 |
| **Intenções do Lex** | `ConsultarEspecialidade`, `BuscarPorLocalidade`, `AgendarConsulta`, `AtendenteHumano`, `FallbackIntent` | Frente 3, 4, 5 |
| **Slots do Lex** | `especialidade` (`Especialidade`), `cidade` (`Cidade`), `profissional_id`, `data`, `horario` | Frente 3, 4, 5 |
| **Atributos de Contato (`gm_*`)** | `gm_canal`, `gm_intencao`, `gm_especialidade`, `gm_cidade`, `gm_resumo`, `gm_motivo_transbordo`, `gm_origem` | Frente 4, 5, 6, 7 |
| **Dataset S3** | `data/guia-medico.json` (lido via `DATA_BUCKET` e `DATA_KEY`) | Frente 2, 4 |

---

## 2. Mapa de Dependências entre as 8 Frentes

```mermaid
flowchart TD
    F1["Frente 1\nInstância Connect + Filas + Usuários"]
    F2["Frente 2\nDataset JSON + S3 + Q in Connect"]
    F3["Frente 3\nBot Lex V2 (pt_BR) + Slots/Intents"]
    F4["Frente 4\nLambda Fulfillment (Python) + IAM"]
    F5["Frente 5\nContact Flows + Transbordo N1 com Contexto"]
    F6["Frente 6\nLanding Page Acessível + Vercel + Widget"]
    F7["Frente 7\nDashboard de Métricas (TMA, Volume, Transbordo)"]
    F8["Frente 8\nDocumentação, Segurança (Zero-Leak) e Evidências QA"]

    F2 -->|Schema JSON| F4
    F3 -->|Contrato de Slots/Payload| F4
    F4 -->|Associação Fulfillment| F3
    F1 -->|Instância + Fila N1| F5
    F2 -->|Domínio Q in Connect| F5
    F3 -->|Alias do Bot Lex| F5
    F5 -->|Flow GM-Entrada-Principal| F6
    F5 -->|Contatos gerados nos testes| F7
    F1 & F2 & F3 & F4 & F5 & F6 & F7 -->|Prints e Exports Sanitizados| F8
```

> **Dica de paralelismo:** As Frentes **1, 2, 3, 4 e 6 (layout HTML/CSS)** podem começar **no Dia 1 ao mesmo tempo**, pois os contratos (JSON, slots do Lex e atributos `gm_*`) já estão definidos no spike!

---

## 3. Escopo Detalhado por Integrante (Frentes 1 a 8)

### Frente 1 — Instância Amazon Connect, Canais, Filas e Perfis
- **Responsável:** `<INTEGRANTE_1>`
- **Branch sugerida:** `feat/frente-1-connect-filas`
- **O que faz:**
  1. Provisiona a instância `guia-medico-<sufixo>` na região acordada (`AWS_REGION`).
  2. Configura o horário de funcionamento (ex.: 24/7 para testes do grupo + simulação de fora de horário).
  3. Cria a fila `Fila-N1-GuiaMedico` e o Routing Profile associado.
  4. Cria usuários de teste (Agente N1 e Supervisor) e reclama temporariamente 1 número de telefone (DID) quando os fluxos de voz forem testados.
- **Depende de:** Ninguém (Frente base).
- **Entrega para o repositório:** Seção de instância/filas em `docs/02-passo-a-passo.md` + print `docs/img/01-instancia-connect.png`.

---

### Frente 2 — Dataset Simulado (S3) e Amazon Q in Connect
- **Responsável:** `<INTEGRANTE_2>`
- **Branch sugerida:** `feat/frente-2-dataset-q`
- **O que faz:**
  1. Revisa/expande `data/guia-medico.json` (25 a 40 especialistas fictícios, cobrindo Salvador, Lauro de Freitas, Feira de Santana, São Paulo, Osasco e Carapicuíba, mais casos de borda) e valida com `scripts/validar_dataset.py`.
  2. Faz upload do JSON no bucket S3 da conta oficial do grupo.
  3. Revisa os arquivos em linguagem natural em `data/q-in-connect/` e configura a base de conhecimento no **Amazon Q in Connect** (ou documenta limitação regional + fallback, se aplicável).
- **Depende de:** Frente 1 (apenas para associar o domínio do Q in Connect à instância do Connect).
- **Entrega para o repositório:** `data/guia-medico.json`, `data/q-in-connect/*.txt`, `scripts/validar_dataset.py` + prints da base de conhecimento.

---

### Frente 3 — Bot Amazon Lex V2 (`pt_BR`) e Experiência Conversacional (Idosos)
- **Responsável:** `<INTEGRANTE_3>`
- **Branch sugerida:** `feat/frente-3-lex-bot`
- **O que faz:**
  1. Constrói o bot `GuiaMedicoBot` no console do Lex V2 (locale `pt_BR`, voz neural Polly adequada para público idoso).
  2. Configura os custom slots `Especialidade` (com sinônimos como "coração", "joelho", "pele") e `Cidade`.
  3. Configura as intenções `ConsultarEspecialidade`, `BuscarPorLocalidade`, `AgendarConsulta`, `AtendenteHumano` e `FallbackIntent`.
  4. Executa a bateria de 15 frases de teste (incluindo linguagem informal e erros de digitação), publica versão + alias e associa à instância do Connect.
- **Depende de:** Frente 4 (para ligar o fulfillment da Lambda no alias do bot; pode testar antes com respostas mock do Lex).
- **Entrega para o repositório:** `lex/intents.md`, `lex/slot-types.json`, `lex/bot-export.json` (sanitizado) e `docs/lex-passo-a-passo.md` + print `docs/img/02-bot-lex-intents.png`.

---

### Frente 4 — AWS Lambda de Fulfillment (Python 3.12), Testes e IAM Mínimo
- **Responsável:** `<INTEGRANTE_4>`
- **Branch sugerida:** `feat/frente-4-lambda`
- **O que faz:**
  1. Mantém e evolui a função `lambda/guia-medico-fulfillment/` (`handler.py`, `busca.py`, `agendamento.py`, `respostas.py`).
  2. Garante que a resposta varie adequadamente entre Chat (lista curta) e Voz (frases pausadas para idosos) e preencha os atributos de sessão `gm_*`.
  3. Mantém 100% dos testes locais passando no `pytest` (`tests/test_busca.py` e `tests/test_agendamento.py`).
  4. Configura a role IAM de menor privilégio (`s3:GetObject` restrito ao objeto `guia-medico.json`) e a permissão de invocação pelo Lex V2.
- **Depende de:** Contrato do schema JSON (Frente 2) e nomes dos slots (Frente 3) — já travados na seção 1 acima.
- **Entrega para o repositório:** Pasta `lambda/guia-medico-fulfillment/` completa + seção de IAM em `docs/01-arquitetura.md`.

---

### Frente 5 — Contact Flows e Transbordo para Agente N1 com Contexto
- **Responsável:** `<INTEGRANTE_5>`
- **Branch sugerida:** `feat/frente-5-flows-transbordo`
- **O que faz:**
  1. Cria os fluxos `GM-Entrada-Principal`, `GM-Transbordo-N1` e `GM-Erro-Generico` no Amazon Connect.
  2. Garante definição de idioma `pt-BR`, captura de `gm_canal` (CHAT ou VOICE), mensagem inicial com aviso de dados simulados e chamada ao `GuiaMedicoBot`.
  3. Configura a regra de 2 falhas seguidas ou pedido de humano -> gravação de `gm_motivo_transbordo`, `gm_especialidade`, `gm_cidade` e `gm_resumo` **antes** da transferência para `Fila-N1-GuiaMedico`.
  4. Exporta os Contact Flows e sanitiza todos os ARNs/IDs de conta antes de salvar em `connect/flows/`.
- **Depende de:** Frente 1 (fila), Frente 3 (bot associado ao Connect) e Frente 4 (Lambda funcionando no bot).
- **Entrega para o repositório:** Exports sanitizados em `connect/flows/`, guia de flows em `docs/02-passo-a-passo.md` + prints do flow e do CCP do agente recebendo os atributos `gm_*`.

---

### Frente 6 — Landing Page Acessível (Vercel HTTPS) e Communications Widget
- **Responsável:** `<INTEGRANTE_6>`
- **Branch sugerida:** `feat/frente-6-landing-widget`
- **O que faz:**
  1. Mantém e refina a página estática em `landing/` com foco em acessibilidade para idosos (fonte `>= 18px`, alto contraste, navegação por teclado, temas claro/escuro, nota de número de telefone/voz).
  2. Publica na Vercel com HTTPS automático, CI/CD e cabeçalhos de segurança (`vercel.json`).
  3. Configura o **Communications Widget** no console do Connect apontando para o flow `GM-Entrada-Principal`, cadastra o domínio da Vercel nos domínios permitidos e injeta no build via variável de ambiente `CONNECT_WIDGET_SNIPPET` usando `scripts/injetar_widget.py` (sem commitar o snippet real).
  4. Valida nota de Acessibilidade > 90 no Lighthouse.
- **Depende de:** O HTML/CSS/JS não depende de ninguém; o teste final do chat depende da Frente 5 (`GM-Entrada-Principal`).
- **Entrega para o repositório:** Pasta `landing/`, `scripts/injetar-widget.sh` e `docs/landing-hospedagem.md` + print da página com chat aberto.

---

### Frente 7 — Dashboard Operacional e Métricas no Amazon Connect
- **Responsável:** `<INTEGRANTE_7>`
- **Branch sugerida:** `feat/frente-7-dashboard`
- **O que faz:**
  1. Configura os relatórios e dashboards nativos (Real-time e Historical Metrics) no Amazon Connect.
  2. Garante visibilidade de: **volume de contatos por canal (chat vs. voz) e por fila**, **Tempo Médio de Atendimento (TMA / AHT)**, **contatos abandonados** e **taxa de transbordo para N1**.
  3. Coordena com o grupo uma rodada de chamadas e chats simulados para popular o dashboard com dados reais de teste.
- **Depende de:** Frente 1 e Frente 5 (para gerar tráfego de contatos na fila e no bot).
- **Entrega para o repositório:** Seção de métricas em `docs/02-passo-a-passo.md` + print do dashboard em `docs/img/04-dashboard-metricas.png`.

---

### Frente 8 — Documentação Consolidada, Segurança (Zero-Leak) e QA de Evidências
- **Responsável:** `<INTEGRANTE_8>`
- **Branch sugerida:** `docs/frente-8-qa-evidencias`
- **O que faz:**
  1. Atua como guardião de segurança do repositório: roda `scripts/verificar-segredos.sh` nos PRs e garante que nenhum export JSON ou print contenha dados sensíveis indesejados.
  2. Executa (ou acompanha) os **4 cenários obrigatórios de homologação** (chat cardiologista, voz ortopedista idoso, transbordo com contexto no CCP e dashboard).
  3. Organiza todos os prints numerados em `docs/img/` e preenche a tabela final em `docs/03-testes-e-evidencias.md`.
  4. Faz a revisão final de coesão do `README.md` e `docs/01-arquitetura.md` para a entrega à Escola da Nuvem.
- **Depende de:** Insumos contínuos das Frentes 1 a 7.
- **Entrega para o repositório:** `docs/03-testes-e-evidencias.md`, revisão de `docs/01-arquitetura.md` e certificação Zero-Leak do repositório.
