# 🏥 VidaPlena Saúde — Guia Médico Omnichannel (Amazon Connect & AI)

![VidaPlena Saúde — Guia Médico Omnichannel](docs/img/banner-hero-guia-medico.png)

[![CI/CD — Qualidade & DevSecOps](https://github.com/caiocesarti/amazon-connect-guia-medico-case1/actions/workflows/ci.yml/badge.svg)](https://github.com/caiocesarti/amazon-connect-guia-medico-case1/actions/workflows/ci.yml)
[![Live Demo](https://img.shields.io/badge/Vercel-Live%20Demo-000000?style=for-the-badge&logo=vercel&logoColor=white)](https://amazon-connect-guia-medico-case1.vercel.app)
[![AWS Region](https://img.shields.io/badge/AWS-us--east--1-FF9900?style=for-the-badge&logo=amazonaws&logoColor=white)](https://aws.amazon.com/connect/)
[![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB?style=for-the-badge&logo=python&logoColor=white)](lambda/guia-medico-fulfillment/)
[![Pytest 78/78](https://img.shields.io/badge/Tests-78%20Passed-10B981?style=for-the-badge&logo=pytest&logoColor=white)](lambda/guia-medico-fulfillment/tests/)
[![Zero-Leak Security](https://img.shields.io/badge/Security-Zero--Leak%20Verified-0B4A35?style=for-the-badge&logo=shield&logoColor=white)](scripts/verificar_segredos.py)
[![License: MIT](https://img.shields.io/badge/License-MIT-F59E0B?style=for-the-badge)](LICENSE)

> **⚠️ Aviso de Dados 100% Simulados (LGPD / HIPAA Safe):** Este repositório utiliza dados **exclusivamente fictícios** (médicos, CRMs, endereços e protocolos) desenvolvidos para a avaliação do **Case 1 — Formação Amazon Connect (Escola da Nuvem — Grupo 5)**. Nenhum dado pessoal ou de saúde real (PII/PHI) é coletado, processado ou armazenado.

---

## 🎯 Visão Geral

Este projeto entrega uma solução completa de atendimento omnichannel (**Chat Web Interativo + Telefonia/Voz**) para a operadora fictícia **VidaPlena Saúde**, modernizando a jornada de consulta ao **Guia Médico** e agendamento de consultas.

* 🌐 **Portal Web em Modo Simulador Interativo (Vercel):** [https://amazon-connect-guia-medico-case1.vercel.app](https://amazon-connect-guia-medico-case1.vercel.app)
* ☁️ **Status do Laboratório AWS:** Ambiente homologado e **encerrado por governança FinOps** após a conclusão do projeto (sem custos recorrentes). O portal publicado permanece 100% funcional em modo simulador local, e todo o blueprint pode ser replicado em qualquer conta AWS via [`docs/02-passo-a-passo.md`](docs/02-passo-a-passo.md).

### Principais Capacidades da Solução:
1. **💬 Autoatendimento Inteligente via Chat:** Interface em Bento Box UI com o *Amazon Connect Communications Widget* oficial integrado, permitindo busca por especialidade e cidade com respostas estruturadas.
2. **📞 Acessibilidade para Beneficiário Idoso (Voz):** URA conversacional humanizada utilizando a voz neural **Camila (Amazon Polly pt-BR)**, sem menus numéricos rígidos ("digite 1, digite 2"), com suporte a termos populares (*"médico do coração"*, *"dor no joelho"*).
3. **⚡ Fulfillment Serverless & Guardrails Clínicos:** Função AWS Lambda (`Python 3.12`) com detecção de emergências críticas (**SAMU 192** com discagem direta `tel:192`), bloqueio de automedicação e geração de protocolo determinístico (`GM-AAAAMMDD-XXXX`).
4. **🧑‍⚕️ Transbordo com Contexto para Agente Humano N1:** Quando solicitado ou em casos complexos, o contato é roteado para a `Fila-N1-GuiaMedico` com injeção automática de atributos de sessão (`gm_*`) no CCP do operador.

---

## 🏛️ Arquitetura da Solução & Fluxo de Dados

![Arquitetura AWS — Guia Médico Omnichannel](docs/img/aws-architecture-2026.png)

```mermaid
flowchart LR
    subgraph Canais["1. Canais de Entrada"]
        Web["🌐 Portal Web VidaPlena\n(Vercel HTTPS + Widget)"]
        Voz["📞 Canal Telefônico / Voz\n(Amazon Polly Camila Neural)"]
    end

    subgraph Connect["2. Amazon Connect Core"]
        FlowIn["🔀 Contact Flow Principal\nGM-Entrada-Principal"]
        FlowN1["🚑 Contact Flow Transbordo\nGM-Transbordo-N1"]
        FilaN1["🎧 Fila-N1-GuiaMedico\nCCP v2 (Agente Humano)"]
        Dash["📊 Analytics & Dashboards\n(TMA, Volume, Abandono)"]
    end

    subgraph Inteligencia["3. IA & Fulfillment Serverless"]
        Lex["🧠 Amazon Lex V2 (pt_BR)\nGuiaMedicoBot\n(Intenções + Sinônimos)"]
        Lambda["⚡ AWS Lambda (Python 3.12)\nguia-medico-fulfillment\n(Busca, Agenda & Guardrails)"]
        S3[("🪣 Amazon S3\ndata/guia-medico.json")]
        Q["✨ Amazon Q in Connect\nBase de Conhecimento (.txt)"]
    end

    Web ==>|"1a. Chat WebSocket"| FlowIn
    Voz ==>|"1b. Chamada de Voz"| FlowIn
    FlowIn ==>|"2. Get Customer Input"| Lex
    Lex <==>|"3. Code Hook Fulfillment"| Lambda
    Lambda <==>|"4. s3:GetObject (Cache em RAM)"| S3
    S3 -.->|"5. Indexação KB"| Q
    FlowIn ==>|"6. Transbordo com Atributos gm_*"| FlowN1
    FlowN1 ==>|"7. Transfer to Queue"| FilaN1
    Q <==>|"8. Sugestão em Tempo Real"| FilaN1
    Connect -.->|"Métricas"| Dash
```

---

## ✅ Matriz de Conformidade com o Case 1

Todos os entregáveis exigidos no escopo do **Case 1 — Guia Médico Omnichannel (Chat Online + Voz)** foram implementados, testados e homologados em ambiente AWS (evidências em [`docs/03-testes-e-evidencias.md`](docs/03-testes-e-evidencias.md)):

| # | Quesito Oficial do Case 1 | Implementação no Projeto | Validação & Evidência | Status |
|---|---|---|---|:---:|
| **1** | **Fluxo funcional no Amazon Connect (Chat e Voz)** | Contact Flows `GM-Entrada-Principal`, `GM-Transbordo-N1` e `GM-Erro-Generico` unificados e publicados. | Validado com chat no navegador e voz via Polly Camila. | **Homologado ✅** |
| **2** | **Bot Amazon Lex V2 com intenções mapeadas** | `GuiaMedicoBot` (pt_BR) com `ConsultarEspecialidade`, `BuscarPorLocalidade`, `AgendarConsulta` e `AtendenteHumano`. | Testado no painel do Lex V2 com áudio neural ativo. | **Homologado ✅** |
| **3** | **Base de conhecimento no Amazon Q in Connect** | 8 documentos temáticos em linguagem natural (`data/q-in-connect/`) sincronizados com o dataset de 30 médicos. | Dataset simulado auditado com schema consistente. | **Homologado ✅** |
| **4** | **Transbordo com preservação de contexto (N1)** | Transferência suave para `Fila-N1-GuiaMedico` com atributos de sessão `gm_*` e nome *"Beneficiário"*. | Testado em produção no CCP v2 ao vivo com atendente real. | **Homologado ✅** |
| **5** | **Dashboard com métricas operacionais** | Monitoramento em tempo real e histórico no Connect: **TMA**, volume de chamadas/chats e abandono. | Relatório configurado na fila N1. | **Homologado ✅** |

---

## 🧪 Quickstart — Testes e Auditorias Locais

O repositório possui uma suíte completa de testes automatizados que rodam localmente e no pipeline de CI/CD:

```bash
# 1. Auditoria DevSecOps (Zero-Leak: sem segredos, ARNs reais ou Account IDs)
python scripts/verificar_segredos.py

# 2. Validação de integridade e cobertura do Dataset de Médicos
python scripts/validar_dataset.py

# 3. Execução dos 78 testes automatizados da Lambda (Busca, Agendamento e Guardrails)
python -m pytest lambda/guia-medico-fulfillment/tests -v
```

---

## ⚖️ Decisões Arquiteturais & Trade-offs

| Decisão | Escolha Adotada (Escopo Case 1) | Trade-off & Caminho Enterprise |
|---|---|---|
| **Runtime & Dependências da Lambda** | Python 3.12 usando exclusivamente `stdlib` + `boto3` nativo (~25 KB, cold start ~40 ms). | Evita falhas de empacotamento e mantém custo zero no Free Tier; em escala, separa-se em Lambdas por domínio com AWS Lambda Powertools. |
| **Persistência do Guia Médico** | JSON no Amazon S3 com cache em memória RAM (`_DATASET_CACHE`) e fallback local para testes offline. | Ideal para catálogo pequeno/estático e testes sem credenciais AWS; em produção real, migra para DynamoDB (GSI) + OpenSearch (*fuzzy search*). |
| **Segurança de Interface (AppSec)** | CSP estrito sem `'unsafe-inline'` em `script-src` (`vercel.json`) e renderização segura sem `innerHTML` em entrada de usuário. | Exige loader externo compilado no build (`injetar_widget.py`), garantindo cabeçalhos Grade A+ e proteção contra DOM-XSS. |
| **FinOps & Disponibilidade Pública** | Laboratório AWS encerrado após homologação; portal publicado na Vercel em Modo Simulador Interativo. | Elimina risco de cobrança recorrente (DID/Connect) mantendo demonstração viva de UX, acessibilidade e guardrails clínicos. |

---

## 📚 Hub de Documentação Técnica (`docs/`)

Para detalhes operacionais, decisões técnicas, tutoriais de console e especificações aprofundadas, consulte os documentos na pasta [`docs/`](docs/):

| Documento | Descrição e Finalidade |
|---|---|
| 🏛️ [**01 — Arquitetura Detalhada & Evolução Enterprise**](docs/01-arquitetura.md) | Contratos `gm_*`, guardrails clínicos, IAM de menor privilégio e blueprint desacoplado de produção. |
| 🚀 [**02 — Passo a Passo Mestre de Provisionamento**](docs/02-passo-a-passo.md) | Guia completo de replicação *bottom-up* no console AWS sem retrabalho (fases 0 a 7). |
| 🧪 [**03 — Roteiro de Homologação & Evidências**](docs/03-testes-e-evidencias.md) | Matriz dos cenários ponta a ponta com prints numerados das telas de homologação. |
| 🧠 [**Achados do Spike & Lições Aprendidas (ADR Log)**](docs/achados-do-spike.md) | Decisões técnicas, pegadinhas reais da AWS (regiões, DID, sanitização de exports) e soluções aplicadas. |
| 🤖 [**Guia de Configuração do Amazon Lex V2**](docs/lex-passo-a-passo.md) | Especificação das intenções, custom slot types médicos e sinônimos populares para voz. |
| 🤝 [**Contratos de Interface & Paralelização de Frentes**](docs/divisao-de-frentes.md) | Estratégia *contract-first* para coordenação paralela da equipe em 8 frentes sem bloqueios. |

---

## 🛡️ Recursos de Segurança, Acessibilidade e Governança

* **Segurança Clínica (Guardrails):** Detecção instantânea de dor no peito / AVC com orientação do **SAMU 192** e bloqueio educativo contra automedicação (implementados na Lambda e replicados no simulador interativo da landing page).
* **AppSec & Zero-Leak:** Pipeline CI/CD com bloqueio automático contra vazamento de credenciais AWS, cabeçalhos CSP/HSTS estritos (`vercel.json`), política IAM sem `"Resource": "*"` e renderização segura contra DOM-XSS no frontend.
* **Proteção FinOps:** Camada anti-bot e limite de turnos por sessão na Lambda/widget, com laboratório AWS desligado após a homologação.

---

## 💰 FinOps — Custos e Como Desligar os Recursos (Teardown AWS)

Ao reproduzir este laboratório na sua conta AWS, siga esta ordem de desligamento ao encerrar os testes para evitar cobranças recorrentes:

1. **Amazon Connect — Número Telefônico (DID):** em *Channels → Phone numbers*, execute **Release** no número alocado imediatamente após os testes de voz (números DID geram cobrança diária mesmo ociosos).
2. **Amazon Connect — Widget e Instância:** remova o *Communications Widget* e exclua a instância do Amazon Connect (*Overview → Remove*).
3. **Amazon Q in Connect / Lex V2:** remova o domínio/base de conhecimento do Q in Connect e exclua o bot `GuiaMedicoBot` (e seus aliases/versões) no Amazon Lex V2.
4. **AWS Lambda & CloudWatch Logs:** exclua a função `guia-medico-fulfillment`, sua role IAM e o log group `/aws/lambda/guia-medico-fulfillment`.
5. **Amazon S3:** esvazie e exclua o bucket criado para `data/guia-medico.json`.
6. **Vercel (Modo Simulador):** remova a variável `CONNECT_WIDGET_SNIPPET` nas configurações do projeto e execute um **Redeploy em Produção** (o build detecta a ausência do snippet e publica automaticamente o portal em modo simulador local sem chamadas à AWS).

---

## 👥 Créditos e Licenciamento

* **Projeto:** Case 1 — Guia Médico Omnichannel via Amazon Connect
* **Programa:** Formação AWS & Amazon Connect — **Escola da Nuvem (Turma Piloto)**
* **Equipe:** **Grupo 5**
* **Licença:** Distribuído sob a licença [MIT](LICENSE).
