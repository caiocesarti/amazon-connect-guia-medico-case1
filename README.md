# 🏥 Saúde: Agendamento de Consulta via Guia Médico (Chat Online + Voz)

[![CI/CD — Qualidade, Testes & DevSecOps](https://img.shields.io/badge/CI%2FCD-GitHub%20Actions-2088FF?style=for-the-badge&logo=github-actions&logoColor=white)](.github/workflows/ci.yml)
[![AWS Region](https://img.shields.io/badge/AWS-us--east--1-FF9900?style=for-the-badge&logo=amazonaws&logoColor=white)](https://aws.amazon.com/connect/)
[![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white)](lambda/guia-medico-fulfillment/)
[![Pytest 77/77](https://img.shields.io/badge/Tests-77%20Passed-10B981?style=for-the-badge&logo=pytest&logoColor=white)](lambda/guia-medico-fulfillment/tests/)
[![Zero-Leak Security](https://img.shields.io/badge/Security-Zero--Leak%20Verified-0B4A35?style=for-the-badge&logo=shield&logoColor=white)](scripts/verificar_segredos.py)
[![License: MIT](https://img.shields.io/badge/License-MIT-F59E0B?style=for-the-badge)](LICENSE)

> **⚠️ Aviso de Dados 100% Simulados (LGPD / HIPAA Safe):** Este projeto utiliza dados **exclusivamente fictícios** (nomes de médicos, números de CRM, endereços, telefones e protocolos de agendamento) desenvolvidos para o **Case 1 — Formação Amazon Connect (Escola da Nuvem — Grupo 5)**. Nenhum dado pessoal ou de saúde real (PII/PHI) é coletado, processado ou armazenado.

---

## 🎯 Visão Geral do Projeto

Beneficiários da operadora fictícia **VidaPlena Saúde** precisam consultar o **Guia Médico** para localizar especialistas credenciados em sua cidade e realizar agendamentos de consultas sem enfrentar filas telefônicas nos cenários comuns, contando com:

1. **💬 Canal Chat Web Omnichannel:** Portal web moderno em **Bento Box UI** (hospedado na **Vercel** com HTTPS automático e CI/CD) integrado ao **Amazon Connect Communications Widget** oficial, com controles nativos de tamanho de fonte (`A-`, `A`, `A+`), alto contraste e modo escuro.
2. **📞 Canal Voz (Beneficiário Idoso):** URA conversacional humanizada utilizando voz neural **Amazon Polly (`Camila` - `pt-BR`)**, desenhada para interpretar a fala em linguagem natural sem comandos rígidos de menu, com **uma pergunta por vez**, leitura pausada de datas e horários, mapeamento de termos populares (*"médico do coração"*, *"dor no joelho"*, *"médico de vista"*) e confirmação explícita antes de agendar.
3. **🤖 Inteligência Conversacional & Fulfillment Serverless:** **Amazon Lex V2 (`pt_BR`)** integrado à função **AWS Lambda (`Python 3.12`)** com **Guardrails Clínicos e de Segurança** (orientação do SAMU 192 para emergências, recusa preventiva de automedicação, bloqueio de injeção de prompt e filtro anti-alucinação de slots), consultando a base credenciada no **Amazon S3 (`data/guia-medico.json`)**, normalizando acentos/sinônimos, limitando a resposta a no máximo **3 opções claras** e emitindo protocolo determinístico (`GM-AAAAMMDD-XXXX`).
4. **🧑‍⚕️ Transbordo Humano Contextualizado (Fila N1 + Amazon Q in Connect):** Quando o beneficiário solicita ajuda humana (`AtendenteHumano`), quando não há especialista na localidade ou após **2 falhas consecutivas de compreensão (`FallbackIntent`)**, o atendimento é transferido para a **`Fila-N1-GuiaMedico`** preservando todos os atributos de sessão (`gm_*`) na tela do agente (CCP) com assistência em tempo real do **Amazon Q in Connect**.

---

## 🏛️ Arquitetura AWS & Fluxo de Dados

![Arquitetura AWS — Guia Médico Omnichannel](docs/img/aws-architecture-2026.png)

### Diagrama de Fluxo e Integração com Setas (End-to-End)

```mermaid
flowchart LR
    subgraph Canais["1. Canais de Entrada (Omnichannel)"]
        Web["🌐 Portal Web VidaPlena\n(Vercel HTTPS)\n+ Communications Widget"]
        Voz["📞 Canal Voz (Telefone/WebRTC)\nBeneficiário Idoso\n(Polly Neural: Camila pt-BR)"]
    end

    subgraph Connect["2. Amazon Connect (guia-medico-case1)"]
        FlowIn["🔀 Contact Flow Principal\nGM-Entrada-Principal\n(Idioma, Canal & Aviso LGPD)"]
        FlowErr["🛡️ Contact Flow Contingência\nGM-Erro-Generico"]
        FlowN1["🚑 Contact Flow Transbordo\nGM-Transbordo-N1\n(Horário & Preservação gm_*)"]
        FilaN1["🎧 Fila-N1-GuiaMedico\nContact Control Panel (CCP)\nAgente N1 + Contexto gm_*"]
        Dash["📊 Analytics & Dashboards\n(TMA, Volume, Abandono)"]
    end

    subgraph IA["3. NLU, IA Generativa & Serverless Fulfillment"]
        Lex["🧠 Amazon Lex V2 (pt_BR)\nGuiaMedicoBot (Alias: Producao)\n4 Intenções + FallbackIntent"]
        Lambda["⚡ AWS Lambda (Python 3.12)\nguia-medico-fulfillment\n(Busca, Filtro & Protocolo)"]
        Guard["🛡️ Guardrails Clínicos & Segurança\nSAMU 192, Automedicação\nAnti-Injeção & Anti-Alucinação"]
        Q["✨ Amazon Q in Connect\nDomínio: guia-medico-q-domain\nAssistente em Tempo Real do Agente"]
    end

    subgraph Storage["4. Camada de Dados & Observabilidade"]
        S3[("🪣 Amazon S3\ndata/guia-medico.json\n+ q-in-connect/*.txt")]
        CW["📈 Amazon CloudWatch\nLogs Estruturados JSON\n(/aws/lambda & /aws/connect)"]
    end

    Web ==>|"1a. HTTPS WebSocket Chat\n(gm_origem=landing)"| FlowIn
    Voz ==>|"1b. Chamada de Voz DID\n(gm_canal=VOICE)"| FlowIn
    FlowIn ==>|"2. Get Customer Input\n(Voz / Texto)"| Lex
    Lex <==>|"3. Code Hook (Fulfillment)\nEvento Lex V2"| Lambda
    Lambda --- Guard
    Lambda <==>|"4. s3:GetObject (IAM Mínimo)\nCache em Memória"| S3
    S3 -.->|"5. Ingestão da Base (KB)\n8 Arquivos .txt"| Q
    FlowIn ==>|"6a. Pedido Humano / Sem Médico /\n2x FallbackIntent + Atributos gm_*"| FlowN1
    FlowIn -.->|"6b. Exceção Técnica"| FlowErr
    FlowErr ==>|"Recuperação Segura"| FlowN1
    FlowN1 ==>|"7. Transfer to Queue\n(Contexto gm_* visível)"| FilaN1
    Q <==>|"8. Sugestão Automática de\nRespostas ao Atendente N1"| FilaN1
    Connect -.->|"Métricas Operacionais"| Dash
    Lambda -.->|"Logs de Auditoria"| CW
    Connect -.->|"Contact Flow Logs"| CW
```

---

## ✅ Status dos Entregáveis e Auditoria Técnica

| # | Frente / Entregável | Artefatos Principais no Repositório | Validação / Auditoria | Status |
| :--- | :--- | :--- | :--- | :---: |
| **01** | **Governança, Arquitetura & Segurança Zero-Leak** | [`README.md`](README.md), [`docs/01-arquitetura.md`](docs/01-arquitetura.md), [`scripts/verificar_segredos.py`](scripts/verificar_segredos.py), [`.github/workflows/ci.yml`](.github/workflows/ci.yml) | Scanner DevSecOps (`0` segredos/ARNs expostos) | ✅ Concluído |
| **02** | **Dataset Simulado + Base Amazon Q in Connect** | [`data/guia-medico.json`](data/guia-medico.json), [`data/q-in-connect/`](data/q-in-connect/), [`scripts/validar_dataset.py`](scripts/validar_dataset.py) | 30 médicos, 7 especialidades, 6 cidades, 8 docs `.txt` validados | ✅ Concluído |
| **03** | **Bot Amazon Lex V2 (`pt_BR`) Acessível para Idosos** | [`lex/intents.md`](lex/intents.md), [`lex/slot-types.json`](lex/slot-types.json), [`lex/bot-export.json`](lex/bot-export.json), [`docs/lex-passo-a-passo.md`](docs/lex-passo-a-passo.md) | 4 intenções + `FallbackIntent`, voz `Camila`, 15 frases homologadas | ✅ Concluído |
| **04** | **AWS Lambda Fulfillment (`Python 3.12`) + IAM Mínimo** | [`lambda/guia-medico-fulfillment/`](lambda/guia-medico-fulfillment/), [`iam-policy.example.json`](lambda/guia-medico-fulfillment/iam-policy.example.json) | **77/77 testes `pytest`** passando (Chat & Voz Idoso, Guardrails Clínicos e Segurança) | ✅ Concluído |
| **05** | **Contact Flows Amazon Connect & Fila N1** | [`connect/flows/GM-Entrada-Principal.json`](connect/flows/GM-Entrada-Principal.json), [`GM-Transbordo-N1.json`](connect/flows/GM-Transbordo-N1.json), [`GM-Erro-Generico.json`](connect/flows/GM-Erro-Generico.json) | Importáveis diretamente no Connect (`2019-10-30`) e publicados | ✅ Concluído |
| **06** | **Portal Web Acessível (Bento UI) + Widget Connect** | [`landing/index.html`](landing/index.html), [`landing/styles.css`](landing/styles.css), [`landing/app.js`](landing/app.js), [`vercel.json`](vercel.json) | Contraste AAA, controles `A-/A+`, injeção segura via variável de ambiente | ✅ Concluído |
| **07** | **Documentação de Replicação, Homologação & FinOps** | [`docs/02-passo-a-passo.md`](docs/02-passo-a-passo.md), [`docs/03-testes-e-evidencias.md`](docs/03-testes-e-evidencias.md), [`docs/divisao-de-frentes.md`](docs/divisao-de-frentes.md) | Roteiro Bottom-Up Zero-Retrabalho para toda a equipe | ✅ Concluído |

---

## 📂 Estrutura Profissional do Repositório

```text
amazon-connect-guia-medico-case1/
├── .github/
│   └── workflows/
│       └── ci.yml                       # Pipeline CI/CD (DevSecOps, Dataset, Contratos JSON e Pytest)
├── connect/
│   └── flows/                           # Contact Flows higienizados prontos para Import no Connect
│       ├── GM-Entrada-Principal.json    # Fluxo principal Omnichannel (Voz + Chat + Lex + Atributos gm_*)
│       ├── GM-Transbordo-N1.json        # Fluxo de transbordo para Fila-N1-GuiaMedico com contexto
│       └── GM-Erro-Generico.json        # Fluxo de contingência para falhas inesperadas
├── data/
│   ├── guia-medico.json                 # Base simulada com 30 especialistas, 7 especialidades e 6 cidades
│   └── q-in-connect/                    # 8 artigos em linguagem natural para o Amazon Q in Connect
├── docs/
│   ├── Case_1_Guia_Medico_Chat_Online.pdf # Enunciado oficial do Case 1 (Escola da Nuvem / Turma Piloto)
│   ├── 01-arquitetura.md                # Decisões arquiteturais, contrato de atributos gm_* e IAM
│   ├── 02-passo-a-passo.md              # Guia mestre de provisionamento AWS (Ordem Bottom-Up)
│   ├── 03-testes-e-evidencias.md        # Matriz dos 4 cenários obrigatórios de homologação e evidências
│   ├── achados-do-spike.md              # Lições aprendidas e soluções de problemas reais do console AWS
│   ├── divisao-de-frentes.md            # Organização de tarefas para os 8 integrantes do Grupo 5
│   ├── landing-hospedagem.md            # Guia de deploy na Vercel + CORS e Security Headers
│   ├── lex-passo-a-passo.md             # Guia completo de configuração do Amazon Lex V2 (pt_BR)
│   ├── COMO_USAR.md                     # Guia rápido de uso das skills e regras do agente
│   ├── PROMPT_INICIAL.md                # Especificação original do Case 1 (Escola da Nuvem)
│   └── img/                             # Diagrama de arquitetura AWS e evidências numeradas
├── lambda/
│   └── guia-medico-fulfillment/         # AWS Lambda em Python 3.12 (Zero dependências externas)
│       ├── handler.py                   # Entrypoint Lex V2, leitura S3 com cache e sessão gm_*
│       ├── busca.py                     # Motor de busca com normalização de acentos e sinônimos
│       ├── interpretacao.py             # Parser tolerante para fala de beneficiário idoso e linguagem natural
│       ├── agendamento.py               # Validação de disponibilidade e geração de protocolo mock
│       ├── respostas.py                 # Formatação adaptativa: Voz pausada (Beneficiário Idoso) vs. Chat estruturado
│       ├── guardrails.py                # Segurança clínica: SAMU 192 (emergências), automedicação, anti-injeção e anti-alucinação
│       ├── guia-medico-fulfillment.zip  # Pacote pronto para Upload direto (.zip) no Console da AWS Lambda
│       ├── iam-policy.example.json      # Política IAM de privilégio mínimo (s3:GetObject + Logs)
│       └── tests/                       # Suíte com 77 testes automatizados (pytest)
├── landing/                             # Portal Web "VidaPlena Saúde" (Bento Box UI Acessível)
│   ├── index.html                       # Interface semântica WCAG AAA com placeholder seguro do Widget
│   ├── styles.css                       # Design System esmeralda, zoom tipográfico e alto contraste
│   ├── app.js                           # Simulador interativo do Guia Médico + integração do Widget
│   └── widget-snippet.example.html      # Template documentado do snippet do Amazon Connect
├── lex/
│   ├── intents.md                       # Especificação de intenções, utterances, prompts e slots
│   ├── slot-types.json                  # Dicionário de sinônimos médicos populares (Especialidade/Cidade)
│   └── bot-export.json                  # Manifesto estruturado do GuiaMedicoBot (pt_BR)
├── scripts/
│   ├── verificar_segredos.py            # Scanner DevSecOps multiplataforma (bloqueia ARNs/IDs/Snippets)
│   ├── validar_dataset.py               # Auditoria de integridade do dataset JSON e casos de borda
│   ├── gerar_q_in_connect.py            # Gerador automatizado da base de conhecimento (.txt)
│   ├── injetar_widget.py                # Injetor seguro do snippet do Connect (Local ou Build Vercel)
│   └── sanitizar_exports.py             # Higienizador automático de JSONs exportados da AWS
├── .env.example                         # Variáveis de ambiente de referência (sem segredos)
├── .gitignore                           # Proteção contra commit de .env, *.zip e widget-snippet.local.html
├── LICENSE                              # Licença MIT
├── vercel.json                          # Configuração de deploy contínuo e build na Vercel
└── README.md                            # Documentação principal do projeto
```

---

## 🚀 Passo a Passo Completo de Provisionamento (Guia de Replicação para a Equipe)

Para que qualquer integrante do grupo replique a infraestrutura completa na AWS **sem retrabalho** (evitando criar um fluxo que depende de um recurso que ainda não existe), siga esta **Ordem Bottom-Up em 7 Fases**.

> 💡 **Guia Detalhado de Console:** Caso queira ver cada clique de tela detalhado, consulte também o [`docs/02-passo-a-passo.md`](docs/02-passo-a-passo.md) e o [`docs/lex-passo-a-passo.md`](docs/lex-passo-a-passo.md).

---

### 🔹 Fase 0: Criar a Instância do Amazon Connect (`us-east-1`)

1. No Console AWS, selecione a região **`us-east-1` (Norte da Virgínia)** — *indispensável para ter suporte simultâneo ao Amazon Connect, Amazon Lex V2 em `pt_BR` com voz neural `Camila` e Amazon Q in Connect*.
2. Acesse **Amazon Connect** -> **Add an instance**:
   * **Identity management:** `Store users in Amazon Connect`
   * **Access URL:** `guia-medico-case1` (ou `guia-medico-<seu-sufixo>`)
   * **Administrator:** crie seu login de administrador para acessar o painel e o CCP.
   * **Telephony:** marque **Incoming calls** e **Outgoing calls**.
   * **Data storage:** mantenha o padrão automático (buckets de gravação/transcrição e logs no CloudWatch).
3. Clique em **Create instance** e aguarde 1 a 2 minutos até o status ficar **`Active`**.

---

### 🔹 Fase 1: Criar o Bucket Amazon S3 e Subir a Base de Dados

1. Acesse **Amazon S3** -> **Create bucket**:
   * **Bucket name:** `guia-medico-dados-<seu-sufixo>` (ex.: `guia-medico-dados-grupo5`)
   * **AWS Region:** `us-east-1`
   * **Block Public Access:** mantenha **marcado** (*Block all public access*).
2. Dentro do bucket criado, crie duas pastas e faça o upload dos arquivos deste repositório:
   * Pasta **`data/`** -> envie o arquivo [`data/guia-medico.json`](data/guia-medico.json).
   * Pasta **`q-in-connect/`** -> envie todos os 8 arquivos `.txt` da pasta [`data/q-in-connect/`](data/q-in-connect/).

---

### 🔹 Fase 2: Criar e Testar a AWS Lambda (`guia-medico-fulfillment`)

1. Empacote o código da Lambda localmente (ou use o `.zip` gerado):
   ```bash
   cd lambda/guia-medico-fulfillment
   zip -r guia-medico-fulfillment.zip handler.py busca.py agendamento.py respostas.py interpretacao.py
   ```
   *(No Windows PowerShell: `Compress-Archive -Path handler.py,busca.py,agendamento.py,respostas.py,interpretacao.py -DestinationPath guia-medico-fulfillment.zip -Force`)*.
   > ⚠️ **Atenção:** O arquivo `interpretacao.py` é essencial para a inteligência de linguagem natural (compreensão de datas brasileiras `DD/MM/YYYY`, nomes compostos de médicos e conversão de fala para idosos).

2. Acesse **AWS Lambda** (`us-east-1`) -> **Create function**:
   * **Function name:** `guia-medico-fulfillment`
   * **Runtime:** `Python 3.12` | **Architecture:** `x86_64`
   * **Execution role:** `Create a new role with basic Lambda permissions`

3. Na aba **Code**, clique em **Upload from -> .zip file**, envie o `guia-medico-fulfillment.zip` e em **Runtime settings -> Edit** configure:
   * **Handler:** `handler.lambda_handler`

4. Na aba **Configuration -> General configuration -> Edit**:
   * **Timeout:** `10 seconds`
   * **Memory:** `128 MB` (baixo consumo e custo zero no Free Tier)

5. Na aba **Configuration -> Environment variables -> Edit**, adicione:
   | Variável | Valor de Exemplo | Descrição |
   |---|---|---|
   | `DATA_BUCKET` | `guia-medico-dados-<seu-sufixo>` | Nome do bucket S3 onde está a base |
   | `DATA_KEY` | `data/guia-medico.json` | Caminho do arquivo JSON no bucket |
   | `LOG_LEVEL` | `INFO` | Nível de detalhamento dos logs |
   | `MAX_SESSION_TURNS` | `30` | Trava FinOps contra loops (máx. 30 mensagens) |

6. Na aba **Configuration -> Permissions**, clique na Role criada para a Lambda e adicione a **Política IAM de Menor Privilégio**:
   * Clique em **Add permissions -> Create inline policy** (aba **JSON**), cole o conteúdo abaixo e salve como `GuiaMedicoS3AndLogsPolicy`:

   ```json
   {
     "Version": "2012-10-17",
     "Statement": [
       {
         "Sid": "LeituraDatasetGuiaMedicoS3",
         "Effect": "Allow",
         "Action": [
           "s3:GetObject"
         ],
         "Resource": "arn:aws:s3:::guia-medico-dados-<seu-sufixo>/data/guia-medico.json"
       },
       {
         "Sid": "EscritaLogsCloudWatchGrupoLambda",
         "Effect": "Allow",
         "Action": [
           "logs:CreateLogGroup",
           "logs:CreateLogStream",
           "logs:PutLogEvents"
         ],
         "Resource": "arn:aws:logs:us-east-1:<ACCOUNT_ID>:log-group:/aws/lambda/guia-medico-fulfillment:*"
       }
     ]
   }
   ```

7. **Permissão para o Amazon Lex V2 invocar a Lambda (Resource-based policy):**
   * *Automática:* Ao configurar a Lambda dentro do Alias `Producao` no Lex V2 (Fase 3), a AWS cria essa permissão automaticamente ao clicar em **Save**.
   * *Manual via AWS CLI (opcional para automação):*
     ```bash
     aws lambda add-permission \
       --function-name guia-medico-fulfillment \
       --statement-id AllowLexV2Invoke \
       --action lambda:InvokeFunction \
       --principal lexv2.amazonaws.com \
       --source-arn "arn:aws:lex:us-east-1:<ACCOUNT_ID>:bot-alias/*/*"
     ```

8. **Teste de Homologação na aba Test da Lambda:**
   * Crie um evento de teste com o JSON abaixo (simulando busca de cardiologista em Salvador):
     ```json
     {
       "messageVersion": "1.0",
       "invocationSource": "FulfillmentCodeHook",
       "inputMode": "Text",
       "inputTranscript": "Procuro cardiologista em Salvador",
       "sessionState": {
         "sessionAttributes": {},
         "intent": {
           "name": "BuscarPorLocalidade",
           "slots": {
             "especialidade": { "value": { "interpretedValue": "cardiologia" } },
             "cidade": { "value": { "interpretedValue": "Salvador" } }
           }
         }
       }
     }
     ```
   * Clique em **Test**. A resposta deve retornar com sucesso listando a **Dra. Mariana Rios Fictícia** e o **Dr. Carlos Eduardo Fictício** com o `dialogAction.type` = `ElicitSlot` para `profissional_id`.

---

### 🔹 Fase 3: Criar o Bot Amazon Lex V2 (`GuiaMedicoBot`) e Associar ao Connect

1. Acesse **Amazon Lex V2** (`us-east-1`) -> **Create bot** -> **Create a blank bot**:
   * **Bot name:** `GuiaMedicoBot`
   * **IAM permissions:** `Create a role with basic Amazon Lex permissions`
   * **COPPA:** `No` | **Idle session timeout:** `5 minutes`
2. **Idioma e Voz:**
   * **Language:** `Portuguese (Brazil) - pt_BR`
   * **Voice interaction:** `Camila` (Engine: `Neural`)
   * **Intent classification confidence score threshold:** `0.40`
3. **Criar os 2 Slot Types Customizados** (valores e sinônimos completos em [`lex/slot-types.json`](lex/slot-types.json)):
   * **`Especialidade`** (*Restrict to slot values*): `cardiologia`, `ortopedia`, `dermatologia`, `pediatria`, `ginecologia`, `oftalmologia`, `clinica_geral` (com sinônimos populares como *coração, ossos, joelho, pele, criança, mulher, vista, clínico*).
   * **`Cidade`** (*Restrict to slot values*): `Salvador`, `Lauro de Freitas`, `Feira de Santana`, `São Paulo`, `Osasco`, `Carapicuíba`.
4. **Criar as 4 Intenções + `FallbackIntent`** (utterances e prompts prontos para copiar em [`lex/intents.md`](lex/intents.md)):
   * **`ConsultarEspecialidade`:** slot `especialidade` (`Especialidade`) + **Fulfillment** com *Use a Lambda function for fulfillment* marcado.
   * **`BuscarPorLocalidade`:** slots `especialidade` (`Especialidade`) e `cidade` (`Cidade`) + **Fulfillment** com Lambda marcada.
   * **`AgendarConsulta`:** slots `especialidade` (`Especialidade`), `cidade` (`Cidade`), `profissional_id` (`AMAZON.AlphaNumeric`), `data` (`AMAZON.Date`), `horario` (`AMAZON.Time`) + **Confirmation prompt** (*"Vamos confirmar: agendar consulta em {especialidade} na cidade de {cidade} para o dia {data} às {horario}. Diga sim para confirmar ou não para alterar."*) + **Fulfillment** com Lambda marcada.
   * **`AtendenteHumano`:** utterances de pedido de ajuda humana + **Fulfillment** com Lambda marcada.
   * **`FallbackIntent`:** ativar **Fulfillment** com Lambda marcada (a Lambda conta `gm_tentativas_fallback` e aciona transbordo na 2ª falha).
5. Clique em **Build** -> depois crie a **Version 1** -> crie o Alias **`Producao`** e, dentro do alias `Producao` -> idioma `Portuguese (Brazil)`, vincule a função Lambda **`guia-medico-fulfillment`**.
6. **Vincular ao Amazon Connect:** no console AWS do **Amazon Connect** -> clique na instância `guia-medico-case1` -> menu lateral **Flows** -> role até **Amazon Lex** -> selecione o Bot `GuiaMedicoBot` e o Alias `Producao` -> clique em **+ Add Amazon Lex Bot**.

---

### 🔹 Fase 4: Configurar o Amazon Q in Connect (`AI Agents`)

1. No Console AWS -> **Amazon Connect** -> clique na instância -> menu lateral **Wisdom / Amazon Q in Connect**:
   * Clique em **Add domain** -> crie o domínio `guia-medico-q-domain`.
   * Em **Knowledge base integration**, crie a integração `guia-medico-kb` apontando para o bucket S3 `guia-medico-dados-<seu-sufixo>` (pasta `q-in-connect/`).

---

### 🔹 Fase 5: Criar a Fila N1 e Importar os 3 Contact Flows no Amazon Connect

1. Abra o painel administrativo do **Amazon Connect** (`https://<sua-instancia>.my.connect.aws`):

2. **Criar a Fila N1:**
   * Vá em **Routing -> Queues -> Add queue**:
   * **Name:** `Fila-N1-GuiaMedico`
   * **Hours of operation:** `Basic Hours` (ou horário comercial padrão)
   * Clique em **Save**.

3. **Associar a Fila ao Perfil de Roteamento do Agente:**
   * Vá em **Users -> Routing profiles -> Basic Routing Profile**:
   * Na seção **Queues**, clique em **Add queue** e selecione `Fila-N1-GuiaMedico`.
   * Marque os canais **Voice** e **Chat** (Priority: `1`, Delay: `0`).
   * Clique em **Save**.

4. **Importar e Publicar os 3 Contact Flows (na ordem estrita de dependência abaixo):**
   * Acesse **Routing -> Flows -> Create flow** -> clique na setinha `▼` ao lado de Save -> **Import (beta)**:
   * **1º Fluxo (`GM-Erro-Generico`):**
     * Importe [`connect/flows/GM-Erro-Generico.json`](connect/flows/GM-Erro-Generico.json).
     * Mensagem de contingência e encerramento seguro.
     * Clique em **Save** e **Publish**.
   * **2º Fluxo (`GM-Transbordo-N1`):**
     * Importe [`connect/flows/GM-Transbordo-N1.json`](connect/flows/GM-Transbordo-N1.json).
     * Clique no bloco **Set working queue** e selecione a fila `Fila-N1-GuiaMedico`.
     * Clique no bloco **Check hours of operation** e selecione `Basic Hours`.
     * Clique em **Save** e **Publish**.
   * **3º Fluxo (`GM-Entrada-Principal`):**
     * Importe [`connect/flows/GM-Entrada-Principal.json`](connect/flows/GM-Entrada-Principal.json).
     * > 💡 **Detalhe Crucial de Governança:** Este fluxo já possui os blocos `SetVoiceCamilaPtBr` (`Camila`, `Neural`) e `SetLanguagePtBr` (`UpdateContactData` com `LanguageCode: "pt-BR"`). Sem a definição explícita do `LanguageCode`, o canal de Chat do Connect tenta chamar o Lex V2 em inglês (`en_US`) e falha.
     * No bloco **Get customer input**, selecione o Bot **`GuiaMedicoBot`** e o Alias **`Producao`**.
     * No primeiro bloco **Transfer to flow** (saída de transbordo), selecione o fluxo **`GM-Transbordo-N1`**.
     * No segundo bloco **Transfer to flow** (saída de erro), selecione o fluxo **`GM-Erro-Generico`**.
     * Clique em **Save** e **Publish**.

5. **Canal de Voz: Ligação via Navegador (WebRTC Sem Custo de Linha) vs. `Claim Phone Number` (PSTN):**
   > 💡 **Decisão Arquitetural FinOps (Zero-Cost Voice):** No Amazon Connect, alocar um número telefônico tradicional (`Claim a phone number` DID ou Toll-Free) gera **cobrança fixa diária de aluguel da linha + tarifa de telecomunicação por minuto (PSTN)**, além de exigir aprovação regulatória para números `+55` (Brasil). Para eliminar custos de telefonia mantendo **100% da experiência real de voz**, adotamos a **Ligação via Navegador (WebRTC / In-App & Web Calling)** integrada ao próprio *Communications Widget*:
   * **Opção A — Ligação via Navegador WebRTC (Recomendada / Custo US$ 0,00 no Free Tier):**
     * Não é necessário alocar (`Claim`) nenhum número telefônico PSTN.
     * Ao habilitar **Web calling** no *Communications Widget* (Fase 6 abaixo) apontando para o fluxo `GM-Entrada-Principal`, o beneficiário clica no ícone de telefone direto na página da Vercel e conversa por voz usando o microfone do computador/celular com a voz neural **Camila (Amazon Polly)**, reconhecimento de fala do **Amazon Lex V2 (`pt_BR`)** e transbordo de voz para o **Agent CCP**.
   * **Opção B — Alocar Número Telefônico Tradicional (`Claim Phone Number` — Opcional, Gera Custo Diário):**
     * Caso deseje testar também por discagem telefônica convencional (PSTN) em outra conta:
     * No painel do Amazon Connect, acesse **Channels -> Phone numbers -> Claim a number**.
     * Escolha a aba **DID (Direct Inward Dialing)** (menor custo diário que *Toll-Free*), selecione o país disponível na sua quota (ex.: `United States (+1)` ou `Brazil (+55)` mediante *Service Quota* aprovada), escolha um número e em **Contact flow / IVR** selecione **`GM-Entrada-Principal`** -> clique em **Save**.
     * ⚠️ **Alerta FinOps:** Números alocados (`Claimed`) são tarifados diariamente pela AWS mesmo sem receber chamadas (aprox. `US$ 0,03/dia` para DID US a `US$ 0,15+/dia` para Toll-Free/internacional, mais minutos de entrada PSTN). **Libere (`Release`) o número imediatamente após concluir os testes.**

---

### 🔹 Fase 6: Publicar a Landing Page (Vercel) e Ativar o Communications Widget

1. No painel do Amazon Connect, acesse **Channels -> Communication widgets -> Add communication widget**:
   * **Name:** `WidgetGuiaMedico`
   * **Channels:** Marque **Chat** e **Web calling** (permite que o beneficiário ligue por voz via WebRTC direto do navegador, sem custo de telefonia).
   * **Contact flows:**
     * **Chat contact flow:** selecione `GM-Entrada-Principal`
     * **Web calling contact flow:** selecione `GM-Entrada-Principal`
   * **Customize widget:** Cor de destaque `#0b4a35` (verde-esmeralda acessível WCAG AAA).
   * **Allowed domains:** Adicione `http://localhost:8080` (para homologação local) e a URL da sua Vercel (`https://<seu-projeto>.vercel.app`).
   * **Security:** Marque `No - I do not want to enable JWT security measures for this widget`.
   * Salve e copie o código `<script>...</script>` gerado.

2. **Liberar Origem Aprovada na Instância (Console AWS):**
   * No Console AWS (fora do painel Connect) -> **Amazon Connect** -> clique no alias da instância `guia-medico-case1`.
   * No menu lateral esquerdo, clique em **Approved origins** (ou *Application integration* -> *Approved origins*).
   * Clique em **+ Add domain** e cadastre o domínio da sua Vercel (ex.: `https://amazon-connect-guia-medico-case1.vercel.app`).

3. **Para Testar Localmente:**
   * Salve o snippet copiado dentro de `landing/widget-snippet.local.html` (ignorado pelo Git).
   * Execute o script injetor e suba o servidor local:
     ```bash
     python scripts/injetar_widget.py
     python -m http.server 8080 --directory landing
     ```
   * Abra `http://localhost:8080` no navegador para testar o widget flutuante.

4. **Para Publicar na Vercel (CI/CD Automático sem Expor Segredos no GitHub):**
   * O repositório já conta com o arquivo [`vercel.json`](vercel.json), que executa `python3 scripts/injetar_widget.py` durante o build da Vercel.
   * Conecte o repositório GitHub na **Vercel**.
   * Em **Project Settings -> Environment Variables**, adicione:
     * **Key:** `CONNECT_WIDGET_SNIPPET`
     * **Value:** *(cole o código completo `<script>...</script>` do seu widget)*
     * **Environment:** marque `Production`, `Preview` e `Development`.
   * Dispare o deploy. A Vercel publicará o portal com certificado SSL/HTTPS gratuito, liberando o microfone para a URA de voz WebRTC e o chat em tempo real!

---

## 🧪 Como Executar os Testes e Auditorias Localmente

O projeto conta com três ferramentas automatizadas de verificação que rodam localmente e também no **GitHub Actions** ([`.github/workflows/ci.yml`](.github/workflows/ci.yml)):

```bash
# 1. Auditoria DevSecOps (Zero-Leak de credenciais, Account IDs, ARNs reais e Snippets)
python scripts/verificar_segredos.py

# 2. Validação de integridade do Dataset JSON e casos de borda
python scripts/validar_dataset.py

# 3. Suíte de 77 testes da AWS Lambda (Busca, Agendamento, Voz Beneficiário Idoso multi-turno, Fallback e Guardrails)
python -m pytest lambda/guia-medico-fulfillment/tests -v
```

### Matriz de Homologação Obrigatória (End-to-End) & Aderência ao Case 1 (PDF)

Todos os cenários descritos no documento oficial [`docs/Case_1_Guia_Medico_Chat_Online.pdf`](docs/Case_1_Guia_Medico_Chat_Online.pdf) foram **testados, homologados e validados ao vivo** no ambiente de produção:

| Cenário do Case 1 | Canal Validado | Entrada / Ação do Usuário | Resultado Obtido na Homologação | Status Oficial |
| :--- | :---: | :--- | :--- | :---: |
| **C1. Consulta de Especialistas & Agendamento Mock** | 💬 Chat Web (Vercel + Connect Widget) | *"Procuro cardiologista em Salvador"* ➔ *"Mariana Rios"* ➔ *"10"* ➔ *"prefiro as 10 horas"* | Bot localizou especialistas com CRM e horários, conduziu o funil sem loops e gerou o protocolo oficial **`GM-20261110-9811`** para Dra. Mariana Rios Fictícia com endereço completo e mensagem humanizada. | **100% Homologado ✅** |
| **C2. Voz & Síntese Neural com Amazon Polly** | 📞 Voz (Microfone do Navegador + Lex V2) | Interação falada: *"Procuro cardiologista em Salvador"* no console do Lex (`TestBotAlias` pt-BR) | O Lex transcreveu a fala (STT) e a **voz neural Camila (`pt-BR`) do Amazon Polly** respondeu falando pausadamente em áudio no alto-falante, com pronúncia humanizada. | **100% Homologado ✅** |
| **C3. Transbordo Humano com Preservação de Contexto** | 💬 Chat ➔ CCP do Agente N1 | Usuário digitou: *"Quero falar com um atendente"* | Bot respondeu com empatia, disparou o contact flow `GM-Transbordo-N1`, preservou atributos `gm_*` e entregou a chamada em tempo real na tela do operador no **Contact Control Panel (CCP)** em status `Available`. | **100% Homologado ✅** |
| **C4. Dashboard de Métricas Operacionais** | 📊 Console Amazon Connect (Historical Metrics) | Criação e salvamento do relatório `Dashboard-GuiaMedico-Case1` filtrando `Fila-N1-GuiaMedico` | Monitoramento configurado com métricas de **Volume (`Contacts handled`)** e **TMA (`Average handle time`)**, permitindo acompanhamento gerencial da operação. | **100% Homologado ✅** |
| **C5. Guardrails de Segurança Clínica & DevSecOps** | 💬 Chat / Voz + Pytest (77 testes) | Emergência (*"Dor forte no peito"*), automedicação (*"Qual remédio tomar?"*), prompt injection e buscas fora da rede | Acionamento imediato de alerta para **SAMU 192** com prioridade de transbordo, recusa educativa de prescrição, sanitização de slots e **Zero-Leak de segredos** verificado. | **100% Homologado ✅** |

#### 📋 Tabela de Conformidade Estrita com os 5 Entregáveis do PDF:
1. **Fluxo funcional no Amazon Connect para chat e voz:** ✅ *Contact flows `GM-Entrada-Principal`, `GM-Transbordo-N1` e `GM-Erro-Generico` publicados e ativos.*
2. **Bot Amazon Lex (pt-BR) com as 3 intenções principais + transbordo:** ✅ *`ConsultarEspecialidade`, `BuscarPorLocalidade`, `AgendarConsulta` e `AtendenteHumano` em `pt_BR` com voz neural Camila.*
3. **Base de conhecimento no Amazon Q in Connect com dados simulados:** ✅ *8 documentos `.txt` em linguagem natural sincronizados no S3 e indexados no domínio do Q in Connect.*
4. **Transbordo para agente N1 com contexto (atributos do contato):** ✅ *Transferência para `Fila-N1-GuiaMedico` com atributos `gm_resumo`, `gm_especialidade` e `gm_cidade` validados no CCP.*
5. **Dashboard básico no Connect (TMA e volume):** ✅ *Relatório histórico configurado e salvo com agrupamento por fila e métricas de desempenho.*

---

## 💰 FinOps: Estimativa de Custos, Proteção na Vercel (15 Dias) e Desligamento

Toda a arquitetura foi desenhada priorizando serviços **Serverless** elegíveis ao **AWS Free Tier** (`us-east-1`) e o uso de **Voz via Navegador (WebRTC)** em vez de telefonia PSTN tradicional (`Claim phone number`).

### 1. Tabela de Custos por Serviço (AWS `us-east-1` + Vercel)

| Serviço | Franquia Gratuita (AWS Free Tier / Hobby) | Tarifa Unitária Excedente (`us-east-1`) | Consumo Estimado (15 Dias / ~300 Testes) | Custo Estimado no Projeto |
| :--- | :--- | :--- | :--- | :---: |
| **Amazon Connect (Chat)** | **500 mensagens/mês** grátis (1º ano) | `US$ 0,004` por mensagem enviada | ~250 mensagens (protegido por cota de 30 msgs/visitante) | **US$ 0,00** |
| **Amazon Connect (Voz via Navegador / WebRTC)** | **90 minutos/mês** de uso do Connect grátis (1º ano) | `US$ 0,018` / min (Connect) + `US$ 0,010` / min (In-App/Web Calling audio) | ~25 minutos de chamadas de voz pelo navegador (sem taxa de linha DID) | **US$ 0,00** *(ou < US$ 0,25 se conta > 12 meses)* |
| **Amazon Connect (`Claim Phone Number` — DID / Toll-Free PSTN)** | 1 número DID local US incluso no Free Tier (primeiros 12 meses); números extras/Toll-Free/BR **tarifados por dia** | **DID US:** `US$ 0,03/dia` + `US$ 0,0022/min` • **Toll-Free US:** `US$ 0,06/dia` + `US$ 0,012/min` • **DID BR (+55):** `~US$ 0,15/dia` + tarifa PSTN | **Não alocado (Substituído por Ligação WebRTC no Navegador)** | **US$ 0,00** *(Economia direta ao evitar `Claim` de número)* |
| **Amazon Lex V2 (Texto + Voz ASR/Polly `Camila`)** | **10.000 requisições de texto** + **5.000 requisições de fala (voz)/mês** (1º ano) | `US$ 0,00075` por texto • `US$ 0,004` por turno de fala (ASR + TTS Neural inclusos no turno Lex) | ~250 turnos de texto + ~80 turnos de voz | **US$ 0,00** |
| **AWS Lambda (`guia-medico-fulfillment`)** | **1.000.000 invocações/mês** + **400.000 GB-s** (Sempre Gratuito) | `US$ 0,20` por 1 milhão de reqs (`128 MB`, média `< 80 ms`) | < 500 invocações totais | **US$ 0,00** |
| **Amazon S3 (`guia-medico.json` + Base Q)** | **5 GB Standard** + **20.000 `GET`** + **2.000 `PUT`/mês** (1º ano) | `US$ 0,023`/GB-mês • `US$ 0,0004` por 1.000 `GET` | < 100 KB armazenados e < 50 `GET` (graças ao cache `_DATASET_CACHE` em RAM na Lambda) | **US$ 0,00** |
| **Amazon CloudWatch Logs** | **5 GB de ingestão e armazenamento/mês** (Sempre Gratuito) | `US$ 0,50` por GB ingerido | < 5 MB de logs JSON estruturados | **US$ 0,00** |
| **Vercel (Frontend + Edge CDN + HTTPS)** | **100 GB de banda/mês** + builds Serverless (Plano Hobby Gratuito) | Gratuito no plano Hobby | < 50 MB de tráfego estático | **US$ 0,00** |
| **TOTAL ESTIMADO (15 DIAS DE AVALIAÇÃO)** | — | — | **Com Voz via Navegador (WebRTC) + Rate Limit de 30 msgs** | **US$ 0,00** |

> 📌 **Por que priorizamos a Ligação via Navegador (WebRTC) em vez do `Claim Phone Number`?**
> 1. **Zero Custo Fixo Diário de Telefonia:** Ao manter um número telefônico reivindicado (`Claimed`) no Amazon Connect durante os 15 dias de avaliação da banca, a conta incorre em cobrança diária contínua de aluguel de linha DID/Toll-Free e fica exposta a chamadas externas não autenticadas na rede telefônica pública (PSTN).
> 2. **Mesma Arquitetura de Voz 100% Real:** A chamada iniciada pelo botão de voz do widget no navegador trafega por WebRTC até o **mesmo Contact Flow (`GM-Entrada-Principal`)**, utiliza a **mesma síntese neural Amazon Polly (`Camila`)**, aciona o **mesmo reconhecimento de voz (ASR) do Amazon Lex V2 (`pt_BR`)**, executa a **mesma AWS Lambda** e transfere o áudio em tempo real para o **mesmo Agent CCP (`Fila-N1-GuiaMedico`)**.
> 3. **Proteção por Domínio Autorizado (`Allowed Domains`):** Diferente de um número telefônico público (que qualquer robô de telemarketing pode discar 24/7 gerando custos por minuto), a chamada WebRTC pelo navegador só pode ser originada a partir do domínio HTTPS autorizado na Vercel e passa pelas travas de Rate Limit abaixo.

---

### 2. As 5 Camadas de Rate Limit e Proteção Contra Custos (15 Dias Público)

Para que a página possa permanecer **pública na Vercel por 15 dias** para avaliação da banca sem risco de cobranças inesperadas ou ataques de bots, implementamos **5 Camadas de Proteção FinOps**:

| Camada de Proteção FinOps | Onde Atua | Como Protege a Conta AWS |
| :--- | :--- | :--- |
| **1. Cota de 30 Mensagens por Visitante no Navegador** | [`scripts/injetar_widget.py`](scripts/injetar_widget.py) (`localStorage`) | Permite que cada avaliador teste múltiplos fluxos completos com folga (**até 30 mensagens por visitante no navegador**), bloqueando abusos repetitivos de uma mesma origem. |
| **2. Trava Hard-Stop na AWS Lambda (`MAX_SESSION_TURNS = 30`)** | [`lambda/guia-medico-fulfillment/handler.py`](lambda/guia-medico-fulfillment/handler.py) | Mesmo que alguém tente contornar o navegador, a própria função Lambda contabiliza `gm_turnos_sessao` nos atributos do Lex V2 e encerra sessões que ultrapassem **30 interações**. |
| **3. Bloqueio Automático de Bots / Crawlers (`navigator.webdriver`)** | [`scripts/injetar_widget.py`](scripts/injetar_widget.py) | Robôs de varredura e navegadores *headless* automatizados são impedidos de inicializar o WebSocket do Amazon Connect, mantendo o consumo exclusivo para avaliadores humanos. |
| **4. Validação Estrita de Origem (*Allowed Domains* + Cache S3)** | Console Amazon Connect + Lambda | O widget só aceita conexões originadas do domínio HTTPS oficial da Vercel, e a Lambda faz **cache em memória** (`_DATASET_CACHE`) do arquivo `guia-medico.json`, reduzindo chamadas `s3:GetObject` a praticamente zero. |
| **5. Simulador Local Gratuito Integrado à UI** | [`landing/app.js`](landing/app.js) | Toda a navegação pelo diretório de 30 médicos, filtros, acessibilidade (`A-/A+`) e pré-visualização rodam 100% no front-end da Vercel (custo AWS **US$ 0,00**). |

### 3. Checklist de Descomissionamento (Após os 15 Dias de Avaliação)

1. **Números de Telefone (Caso tenha feito `Claim` opcional de DID / Toll-Free no Amazon Connect):** cobram taxa diária enquanto estiverem alocados (`Claimed`). Caso tenha alocado algum número para teste telefônico extra, vá imediatamente em **Channels -> Phone numbers**, selecione o número e clique em **Release**.
2. **Ordem de Exclusão Pós-Avaliação Final:**
   * **Amazon Connect:** liberar eventuais números de telefone -> excluir a instância `guia-medico-case1`.
   * **Amazon Q in Connect:** excluir a integração `guia-medico-kb` e o domínio `guia-medico-q-domain`.
   * **Amazon Lex V2:** excluir o bot `GuiaMedicoBot`.
   * **AWS Lambda & CloudWatch:** excluir a função `guia-medico-fulfillment` e os Log Groups `/aws/lambda/guia-medico-fulfillment` e `/aws/connect/guia-medico-case1`.
   * **Amazon S3:** esvaziar e excluir o bucket `guia-medico-dados-<seu-sufixo>`.

---

## 🏗️ Evolução para Produção Real (Enterprise) — Arquitetura Desacoplada

Para o escopo educacional e de homologação do **Case 1**, a função AWS Lambda foi arquitetada propositalmente como um **"Monólito Serverless Enxuto"** (~800 linhas, **25 KB compactada**, zero dependências externas, cold start de ~40 ms e execução em ~3 ms). Esse desenho garante confiabilidade máxima, ausência de falhas de deploy em contêineres e custo zero no AWS Free Tier.

Contudo, ao transportar essa solução para uma operadora de saúde em **larga escala corporativa** (centenas de milhares de beneficiários e dezenas de milhares de médicos credenciados), a arquitetura seria **desacoplada em microsserviços orientados a eventos**:

```
                              ┌─────────────────────────┐
                              │   Amazon Lex V2 / IVR   │
                              └────────────┬────────────┘
                                           │
                                           ▼
                            ┌─────────────────────────────┐
                            │   Lambda: Router / Adapter  │  (Validação de Schema & Sanitização)
                            └──────┬───────────────┬──────┘
                                   │               │
              ┌────────────────────┘               └───────────────────┐
              ▼                                                        ▼
       ┌──────────────────────────────┐              ┌───────────────────────────────────┐
       │ Lambda: Busca Especialistas  │              │ Lambda: Agendamento & Reserva     │
       └──────────────┬───────────────┘              └─────────────────┬─────────────────┘
                      │                                                │
                      ▼                                                ▼
       ┌──────────────────────────────┐              ┌───────────────────────────────────┐
       │  Amazon OpenSearch Service   │              │  Barramento / ERP Hospitalar      │
       │  (Fuzzy search, geolocaliz.) │              │  (Tasy, MV Soul, HL7 / FHIR)      │
       │      + DynamoDB (GSI)        │              │  Controle de Concorrência (Lock)  │
       └──────────────────────────────┘              └───────────────────────────────────┘
```

### Principais Pilares da Transição Enterprise:

1. **Separação de Responsabilidades (Clean Architecture):**
   * **Adapter / Controller:** Uma Lambda leve dedicada a converter eventos do Lex V2/Connect e retornar o schema esperado.
   * **Single-Purpose Lambdas:** Separação física entre a lógica de *Busca de Rede* e o motor de *Agendamento*, permitindo escalabilidade, deploy e alocação de memória independentes.

2. **Camada de Dados & Busca Semântica (Adeus ao JSON local):**
   * **Amazon DynamoDB:** Armazenamento dos profissionais com chaves de partição e índices secundários globais (GSI) por `Cidade` e `Especialidade`, garantindo latência de leitura inferior a 5 ms.
   * **Amazon OpenSearch Service:** Indexação da rede para busca fonética e difusa (*fuzzy search*) de sinônimos populares (*"médico de vista"*, *"oftalmo"*, *"médico de osso"*) e ordenação por proximidade geográfica (raio de distância por CEP/geolocalização).

3. **Integração com ERP Hospitalar & Concorrência de Agenda (HIS):**
   * Conexão transacional direta com sistemas legados hospitalares (ex.: **Tasy, MV Soul, Pixeon, Epic**) sob os padrões **HL7 / FHIR**.
   * Implementação de **trava otimista (optimistic locking)** de agenda para evitar *double booking* (duas pessoas confirmando a mesma vaga simultaneamente).
   * Notificação assíncrona pós-agendamento via **Amazon EventBridge** / **Amazon SQS** disparando SMS e WhatsApp (Amazon Pinpoint) com lembrete 24h antes.

4. **Guardrails Clínicos Nativos com IA Generativa & LGPD:**
   * Migração das regras regex locais para o **Amazon Bedrock Guardrails** e **Amazon Comprehend Medical**, realizando mascaramento de dados sensíveis de saúde (PII/PHI) e detecção contextual de sintomas graves em conformidade estrita com LGPD e HIPAA.

5. **Observabilidade Corporativa (AWS Lambda Powertools):**
   * **Tracer:** Rastreamento distribuído de ponta a ponta com **AWS X-Ray** para auditoria de latência entre cada salto de rede.
   * **Logger:** Logs estruturados em formato JSON padronizado com correlação de `contactId` no **Amazon CloudWatch Logs**.
   * **Metrics:** Emissão de KPIs de negócio em tempo real (ex.: `TaxaConversaoAutoatendimento`, `EspecialidadeSemVaga`).

---

## 👥 Créditos e Licenciamento

* **Projeto:** Case 1 — Guia Médico Omnichannel via Amazon Connect
* **Programa:** Formação AWS & Amazon Connect — **Escola da Nuvem**
* **Equipe:** **Grupo 5** (organização das 8 frentes detalhada em [`docs/divisao-de-frentes.md`](docs/divisao-de-frentes.md))
* **Licença:** Distribuído sob a licença **MIT**. Veja [`LICENSE`](LICENSE) para mais informações.
