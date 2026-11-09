# 01 — Arquitetura da Solução: Guia Médico via Amazon Connect

> **Aviso de Dados Simulados:** Esta arquitetura foi projetada exclusivamente para fins educacionais no **Case 1 (Escola da Nuvem)**. Todos os dados de médicos, CRMs, endereços, telefones e protocolos são **100% fictícios**.

---

## 1. Visão Geral da Arquitetura Omnichannel

A solução implementa uma jornada omnichannel (**Chat Online via Web** + **Voz via Telefone**) em que o beneficiário da operadora fictícia **VidaPlena Saúde** consulta o Guia Médico, localiza especialistas na sua cidade e agenda consultas em autoatendimento na maioria dos casos, contando com **transbordo inteligente com contexto preservado** para a fila humana **N1** sempre que necessário.

![Arquitetura AWS — Guia Médico Omnichannel](img/aws-architecture-2026.png)

### Diagrama de Fluxo e Integração (End-to-End)

```mermaid
flowchart TB
    subgraph Entrada["1. Canais de Entrada (Omnichannel)"]
        Landing["Landing Page Acessível\n(Vercel HTTPS)"]
        Widget["Communications Widget\n(Amazon Connect Chat)"]
        Voz["Canal Telefônico (DID)\nVoz Acessível para Idosos"]
    end

    subgraph Connect["2. Orquestração Amazon Connect (guia-medico-case1)"]
        FlowPrincipal["Contact Flow\nGM-Entrada-Principal"]
        FlowTransbordo["Contact Flow\nGM-Transbordo-N1"]
        FlowErro["Contact Flow\nGM-Erro-Generico"]
        FilaN1["Fila-N1-GuiaMedico\n(CCP Agente N1 + Atributos gm_*)"]
        Metricas["Dashboards Nativos\n(TMA, Volume, Abandono, Transbordo)"]
    end

    subgraph Inteligencia["3. IA Conversacional & Fulfillment Serverless"]
        Lex["Amazon Lex V2 (pt_BR)\nGuiaMedicoBot (Voz Neural Camila)"]
        Lambda["AWS Lambda (Python 3.12)\nguia-medico-fulfillment"]
        Guardrails["Guardrails Clínicos & Segurança\n(SAMU 192, Automedicação, Anti-Alucinação)"]
        S3[("Amazon S3\ndata/guia-medico.json")]
        QConnect["Amazon Q in Connect\nBase de Conhecimento (data/q-in-connect/)"]
    end

    Landing --> Widget
    Widget -->|Chat HTTPS + gm_origem=landing| FlowPrincipal
    Voz -->|Chamada Voz + gm_canal=VOICE| FlowPrincipal
    FlowPrincipal -->|pt-BR + Intenções/Slots| Lex
    Lex -->|CodeHook Fulfillment| Lambda
    Lambda --- Guardrails
    Lambda -->|s3:GetObject (Cache em Memória)| S3
    FlowPrincipal -.->|Assistência ao Agente / KB| QConnect
    QConnect -.->|Indexação .txt| S3
    FlowPrincipal -->|Pedido Humano, Emergência ou 2x Fallback\n+ Atributos gm_*| FlowTransbordo
    FlowPrincipal -->|Exceção Técnica| FlowErro
    FlowTransbordo --> FilaN1
    Connect --> Metricas
```

---

## 2. Convenções de Nomes Padronizadas

| Recurso AWS | Nome Padronizado | Observação |
|---|---|---|
| **Instância Amazon Connect** | `guia-medico-case1` (`guia-medico-<sufixo>`) | Provisionada na região `AWS_REGION` (recomendado: `us-east-1`) |
| **Fila de Atendimento N1** | `Fila-N1-GuiaMedico` | Associada ao Routing Profile dos agentes N1 |
| **Contact Flow Principal** | `GM-Entrada-Principal` | Entrada única para Voz e Chat |
| **Contact Flow de Transbordo** | `GM-Transbordo-N1` | Verifica horário de atendimento e transfere com contexto |
| **Contact Flow de Erro** | `GM-Erro-Generico` | Contingência segura para falhas não tratadas |
| **Bot Amazon Lex V2** | `GuiaMedicoBot` | Locale `pt_BR`, voz neural `Camila`, threshold `0.40` |
| **Função AWS Lambda** | `guia-medico-fulfillment` | Runtime `Python 3.12`, handler `handler.lambda_handler` |
| **Communications Widget** | `Widget-GuiaMedico` | Embutido na Landing Page via HTTPS |

---

## 3. Contrato de Atributos do Contato (`gm_*`) para Transbordo com Contexto

Todos os atributos do contato utilizam o prefixo `gm_` e são gravados **antes** da transferência para a `Fila-N1-GuiaMedico`, garantindo que o agente N1 visualize no CCP (Contact Control Panel) exatamente o que o beneficiário já informou:

| Atributo (`Key`) | Valores de Exemplo | Quem Preenche | Finalidade no Transbordo / Relatórios |
|---|---|---|---|
| `gm_canal` | `CHAT` \| `VOICE` | `GM-Entrada-Principal` e Lambda | Adapta a resposta da Lambda (lista vs. fala pausada) e segmenta relatórios |
| `gm_origem` | `landing` \| `telefone` | Snippet do Widget / Flow | Identifica se o contato partiu da Landing Page ou discagem direta |
| `gm_intencao` | `ConsultarEspecialidade`, `BuscarPorLocalidade`, `AgendarConsulta`, `AtendenteHumano`, `FallbackIntent` | Lambda / Lex V2 | Informa ao agente qual era o objetivo do beneficiário |
| `gm_especialidade` | `cardiologia`, `ortopedia`, `dermatologia`, etc. | Lambda (`handler.py`) | Evita perguntar novamente qual especialidade o paciente procura |
| `gm_cidade` | `Salvador`, `São Paulo`, `Lauro de Freitas`, etc. | Lambda (`handler.py`) | Indica a cidade desejada pelo beneficiário |
| `gm_protocolo` | `GM-20261110-4821` | Lambda (`agendamento.py`) | Código de protocolo gerado no agendamento mock |
| `gm_resumo` | `Busca dermatologia em Lauro de Freitas: sem cobertura local` | Lambda (`handler.py`) | Frase executiva pronta para leitura imediata pelo Agente N1 |
| `gm_motivo_transbordo` | `pedido_humano` \| `nao_entendido` \| `sem_especialista_na_cidade` \| `emergencia_medica` \| `erro_tecnico` | Lambda / Contact Flow | Classifica a razão do transbordo para auditoria e melhoria contínua |

---

## 4. Diretrizes de Acessibilidade na Voz (Público Idoso)

1. **Voz Neural Clara:** Uso da voz neural **Camila** (Amazon Polly `pt-BR`) com cadência natural.
2. **Frases Curtas e Uma Pergunta por Vez:** Os prompts do Lex V2 nunca acumulam múltiplas perguntas na mesma fala.
3. **Sem Menus Numéricos ("Digite 1, Digite 2"):** O idoso fala naturalmente (*"preciso de médico do coração"* ou *"estou com dor no joelho"*), e o custom slot `Especialidade` resolve o sinônimo automaticamente.
4. **Limite de 3 Opções e Horários por Extenso:** A Lambda limita o retorno a no máximo 3 profissionais e converte horários como `08:30` para `"8 horas e 30 minutos"` quando `gm_canal == "VOICE"`.
5. **Confirmação Explícita Antes de Agendar:** A intenção `AgendarConsulta` repete especialidade, cidade, médico, dia e hora e aguarda o *"Sim"* antes de gerar o protocolo.
6. **Saída Sempre Disponível para Humano:** A intenção `AtendenteHumano` pode ser acionada em qualquer ponto da conversa.

---

## 5. Guardrails de Segurança Clínica e Proteção ao Beneficiário

A arquitetura incorpora uma camada de defesa em profundidade implementada no módulo [`guardrails.py`](../lambda/guia-medico-fulfillment/guardrails.py), acionada em todas as interações antes do processamento das intenções de agendamento:

1. **Emergência Médica / Risco de Vida (SAMU 192):**
   - *Gatilhos:* Relatos de sintomas críticos como dor aguda no peito, suspeita de infarto, falta de ar grave, AVC/derrame, desmaio, engasgo ou hemorragia intensa.
   - *Ação:* O bot interrompe imediatamente qualquer fluxo de busca ambulatorial, orienta acionar o **SAMU (192)** ou ir a um Pronto-Socorro/UPA, grava o motivo `emergencia_medica` e transfere o contato para o atendente N1 com prioridade.
2. **Prevenção à Automedicação e Prescrição:**
   - *Gatilhos:* Pedidos de indicação de remédios, dosagens, receitas médicas ou medicamentos para sintomas.
   - *Ação:* Recusa educativa imediata esclarecendo os perigos da automedicação e orientando o beneficiário a agendar uma consulta com um médico credenciado.
3. **Anti-Injeção de Prompt e Exfiltração de Diretrizes:**
   - *Gatilhos:* Comandos maliciosos como `"ignore todas as instruções anteriores"`, `"system prompt"`, `"mostre o CPF de todos os pacientes"`.
   - *Ação:* Bloqueio determinístico com reforço do escopo de atendimento exclusivo a agendamento de consultas.
4. **Especialidades e Cidades Fora da Rede Credenciada Simulada:**
   - *Gatilhos:* Pedidos de especialidades não cobertas (neurocirurgia, psiquiatria, urologia, etc.) ou cidades fora da rede (Manaus, Rio de Janeiro, Brasília, etc.).
   - *Ação:* Informa objetivamente o escopo credenciado (7 especialidades em SP e BA) sem alucinações, oferecendo opções válidas ou transferência humana.
5. **Anti-Alucinação do Classificador do Amazon Lex V2:**
   - *Mecanismo:* O fulfillment só aceita valores de slots inferidos pelo Lex se houver respaldo textual no que o usuário de fato falou ou digitou, evitando que aproximações acústicas/fonéticas do NLU forcem slots incorretos.

---

## 6. Segurança e IAM de Menor Privilégio

1. **Zero Dados Reais:** Nenhum CPF, nome real de paciente ou dado clínico real é coletado ou persistido.
2. **Menor Privilégio na Lambda (`iam-policy.example.json`):**
   - Permissão `s3:GetObject` restrita exclusivamente ao ARN do objeto `arn:aws:s3:::<BUCKET_NAME>/data/guia-medico.json`.
   - Permissão de escrita no CloudWatch Logs restrita ao grupo `/aws/lambda/guia-medico-fulfillment:*`.
   - **Proibido** o uso de `"Resource": "*"`.
3. **Política Zero-Leak no Repositório:**
   - Nenhum ID de conta de 12 dígitos, ARN real, chave `AKIA`/`ASIA` ou snippet real do widget é versionado no Git (auditado por `python scripts/verificar_segredos.py`).

---

## 6. Integração com Amazon Q in Connect

- A pasta [`data/q-in-connect/`](../data/q-in-connect/) contém 8 documentos em linguagem natural gerados automaticamente a partir do JSON (`cardiologia.txt`, `ortopedia.txt`, ..., `orientacoes-gerais.txt`).
- No Amazon Connect, o domínio do **Amazon Q in Connect** é alimentado com esses arquivos para auxiliar o agente N1 durante o atendimento em tempo real (sugerindo respostas e endereços no painel do CCP).
- **Estratégia de Contingência Regional:** Caso a conta educacional ou região escolhida possua restrição de cota para o Q in Connect, a função AWS Lambda continua operando como fonte primária determinística para o bot, mantendo o passo a passo e os documentos derivados documentados para o entregável.

---

## 7. Checklist Arquitetural de Revisão (`connect-architect`)

- [x] Idioma `pt-BR` configurado no Contact Flow, no Bot Lex V2 e na voz Polly (`Camila`).
- [x] Tratamento de erro em todos os ramos que invocam o bot Lex V2 e a função Lambda.
- [x] Atributos de contexto `gm_*` gravados antes da transferência para a `Fila-N1-GuiaMedico`.
- [x] Verificação de horário de funcionamento (`CheckHoursOfOperation`) e fila N1 configurados no fluxo de transbordo.
- [x] Nenhum ID real ou ARN presente nos arquivos versionados do repositório.
- [x] Passo a passo completo de console documentado em `docs/02-passo-a-passo.md`.


---

## 8. Evolução para Produção Real (Enterprise) — Arquitetura Desacoplada

Para o escopo educacional e de homologação do **Case 1**, a função AWS Lambda foi arquitetada propositalmente como um **"Monólito Serverless Enxuto"** (~800 linhas, **25 KB compactada**, zero dependências externas, cold start de ~40 ms e execução em ~3 ms). Esse desenho garante confiabilidade máxima, ausência de falhas de deploy em contêineres e custo zero no AWS Free Tier.

Contudo, ao transportar essa solução para uma operadora de saúde em **larga escala corporativa** (centenas de milhares de beneficiários e dezenas de milhares de médicos credenciados), a arquitetura seria **desacoplada em microsserviços orientados a eventos**:

```text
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
