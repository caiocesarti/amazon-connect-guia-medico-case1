# 02 — Passo a Passo Mestre de Console (Ordem Zero-Retrabalho)

Este guia consolida **toda a implantação no console da AWS e na Vercel** na **ordem exata de dependência de baixo para cima (*Bottom-Up*)**. Seguindo esta sequência, você nunca precisará voltar a uma tela anterior porque um recurso dependente ainda não existia.

---

## Visão Geral da Sequência de Implantação

```mermaid
flowchart LR
    P0["Fase 0\nInstância Connect\n(Já Criada ✅)"] --> P1["Fase 1\nBucket S3 +\nguia-medico.json"]
    P1 --> P2["Fase 2\nLambda Python 3.12\n+ IAM Mínimo"]
    P2 --> P3["Fase 3\nBot Lex V2 (pt_BR)\n+ Vínculo Lambda"]
    P3 --> P4["Fase 4\nAmazon Q in Connect\n(Base .txt)"]
    P4 --> P5["Fase 5\nFila N1 + 3 Contact\nFlows no Connect"]
    P5 --> P6["Fase 6\nDeploy Vercel +\nWidget do Connect"]
    P6 --> P7["Fase 7\nDashboard Nativo\n& Homologação"]
```

---

## Fase 0: Instância do Amazon Connect (`guia-medico-case1`) — *Já Concluída ✅*

- **Região:** `us-east-1` (Norte da Virgínia)
- **Alias / URL de Acesso:** `https://<INSTANCE_ALIAS>.my.connect.aws`
- 📸 **Print de Evidência 01:** Salve a captura da visão geral da instância ativa como `docs/img/01-instancia-connect.png`.

---

## Fase 1: Bucket S3 e Upload do Dataset (`data/guia-medico.json`)

1. No console da AWS (em `us-east-1`), abra o **Amazon S3** e clique em **Create bucket**.
2. **Bucket name:** escolha um nome único, ex.: `guia-medico-dados-<SEU_SUFIXO>` (anote esse nome para usar em `DATA_BUCKET`).
3. Mantenha **Block all public access MARCADO** e clique em **Create bucket**.
4. Entre no bucket criado -> clique em **Create folder** -> nomeie como **`data`** -> **Create folder**.
5. Entre na pasta `data/` -> clique em **Upload** -> **Add files** -> selecione o arquivo [`data/guia-medico.json`](../data/guia-medico.json) do repositório e clique em **Upload**.

---

## Fase 2: Função AWS Lambda (`guia-medico-fulfillment`) e IAM

1. No console da AWS (`us-east-1`), abra o **AWS Lambda** -> **Create function** -> **Author from scratch**:
   - **Function name:** `guia-medico-fulfillment`
   - **Runtime:** `Python 3.12`
   - **Architecture:** `x86_64`
   - Clique em **Create function**.
2. **Subir o Código da Função (ZIP Pré-Empacotado):**
   - Na aba **Code**, clique em **Upload from** -> **.zip file** e selecione o pacote pré-empacotado:
     - [`lambda/guia-medico-fulfillment/guia-medico-fulfillment.zip`](../lambda/guia-medico-fulfillment/guia-medico-fulfillment.zip)
   - *(Alternativamente, suba os 6 arquivos Python: `handler.py`, `busca.py`, `agendamento.py`, `interpretacao.py`, `respostas.py` e `guardrails.py`)*.
   - Clique em **Save** (ou **Deploy**).
   - Role até **Runtime settings** -> clique em **Edit** -> altere **Handler** de `lambda_function.lambda_handler` para:
     ```text
     handler.lambda_handler
     ```
     e clique em **Save**.
3. **Configurar Variáveis de Ambiente e Timeout:**
   - Vá em **Configuration -> Environment variables -> Edit**:
     - `DATA_BUCKET` = `guia-medico-dados-<SEU_SUFIXO>` *(nome do bucket criado na Fase 1)*
     - `DATA_KEY` = `data/guia-medico.json`
     - `LOG_LEVEL` = `INFO`
   - Vá em **Configuration -> General configuration -> Edit** e altere o **Timeout** para `10 sec`.
4. **Adicionar Permissão IAM de Menor Privilégio para ler o S3:**
   - Vá em **Configuration -> Permissions** e clique no nome da **Role** em *Execution role*.
   - Na tela do IAM, clique em **Add permissions -> Create inline policy -> JSON**.
   - Cole o conteúdo de [`lambda/guia-medico-fulfillment/iam-policy.example.json`](../lambda/guia-medico-fulfillment/iam-policy.example.json) substituindo `<BUCKET_NAME>`, `<REGION>` e `<ACCOUNT_ID>` pelos seus valores, nomeie como `GuiaMedicoS3ReadOnly` e salve.
5. **Testar a Lambda no Console:**
   - Na aba **Test** da Lambda, crie o evento `TesteBuscaSalvador` colando o JSON de [`lambda/guia-medico-fulfillment/tests/eventos/buscar_por_localidade.json`](../lambda/guia-medico-fulfillment/tests/eventos/buscar_por_localidade.json) e clique em **Test**. Verifique se retorna `state: "Fulfilled"` listando a Dra. Mariana Rios Fictícia!

---

## Fase 3: Bot Amazon Lex V2 (`GuiaMedicoBot`) e Associação ao Connect

> 💡 **Atalho de Importação Automática (1 minuto):** Em vez de cadastrar slots e intenções manualmente, no console do **Amazon Lex V2 -> Bots**, clique em **Actions -> Import**, nomeie como **`GuiaMedicoBot`**, selecione o pacote pronto [`lex/GuiaMedicoBot-LexV2-Import.zip`](../lex/GuiaMedicoBot-LexV2-Import.zip), marque **Create a role with basic Amazon Lex permissions**, **COPPA: No** e clique em **Import**. Depois vá direto ao item 4 abaixo (vincular a Lambda ao Alias e clicar em **Build**)!

Para criação manual passo a passo, siga [`docs/lex-passo-a-passo.md`](lex-passo-a-passo.md):
1. Crie o bot **`GuiaMedicoBot`** com idioma **Portuguese (BR) — `pt_BR`**, voz neural **Camila** e threshold **`0.40`**.
2. Cadastre os Slot Types **`Especialidade`** e **`Cidade`** (com valores e sinônimos de [`lex/slot-types.json`](../lex/slot-types.json)).
3. Cadastre as intenções **`ConsultarEspecialidade`**, **`BuscarPorLocalidade`**, **`AgendarConsulta`** (com confirmação explícita ativada) e **`AtendenteHumano`**, marcando **Use a Lambda function for fulfillment** nas 3 primeiras.
4. Vincule a função **`guia-medico-fulfillment`** ao idioma `Portuguese (BR)` do alias do bot (em **Aliases -> TestBotAlias / Producao -> Portuguese (BR)**).
5. Clique em **Build** e teste as 15 frases no painel **Test**.
   - 📸 **Print de Evidência 02:** Salve a captura como `docs/img/02-bot-lex-intents.png`.
6. **Associar ao Amazon Connect:**
   - No console AWS -> **Amazon Connect** -> instância `guia-medico-case1` -> **Flows** -> seção **Amazon Lex** -> selecione `GuiaMedicoBot` e o Alias -> **+ Add Amazon Lex Bot**.

---

## Fase 4: Base de Conhecimento no Amazon Q in Connect

1. No console AWS -> **Amazon Connect** -> instância `guia-medico-case1` -> menu lateral **Amazon Q in Connect** (ou *Wisdom*).
2. Clique em **Add domain**:
   - **Domain name:** `kb-guia-medico-case1`
   - **Knowledge base integration:** crie uma nova Knowledge Base gerenciada ou conectada ao S3.
3. Faça upload dos 8 arquivos `.txt` gerados em [`data/q-in-connect/`](../data/q-in-connect/) (`cardiologia.txt`, `ortopedia.txt`, `dermatologia.txt`, `pediatria.txt`, `ginecologia.txt`, `oftalmologia.txt`, `clinica-geral.txt`, `orientacoes-gerais.txt`).
   - *(Observação: Caso a sua conta educacional apresente restrição para criação de domínio do Q in Connect, registre o print da tela e documente conforme a seção 6 de `docs/01-arquitetura.md`; o bot continuará funcionando 100% via Lambda + S3).*

---

## Fase 5: Configurar Fila N1, Perfil de Roteamento e Contact Flows no Amazon Connect

Acesse o painel da sua instância (`https://<INSTANCE_ALIAS>.my.connect.aws`) com seu usuário administrador.

### 5.1. Criar a Fila `Fila-N1-GuiaMedico`
1. No menu lateral esquerdo do Connect (ícone de bússola **Routing** -> **Queues**), clique em **Add new queue**:
   - **Name:** `Fila-N1-GuiaMedico`
   - **Description:** `Fila de atendimento humano N1 com contexto do Guia Médico`
   - **Hours of operation:** selecione `BasicHours` (24/7 para facilitar seus testes).
   - Clique em **Save**.

### 5.2. Associar a Fila ao Perfil de Roteamento do seu Agente
1. Vá em **Users -> Routing profiles** -> clique em **Basic Routing Profile** (ou crie `Perfil-Agente-N1`).
2. Em **Queues**, adicione a fila **`Fila-N1-GuiaMedico`**, marque os canais **Voice** e **Chat**, e clique em **Save**.

### 5.3. Criar os 3 Contact Flows
Vá em **Routing -> Flows** e crie os 3 fluxos abaixo (você pode montar visualmente ou importar os templates de [`connect/flows/`](../connect/flows/) ajustando os blocos que apontam para sua fila e seu bot):

#### A) Fluxo 1: `GM-Erro-Generico`
1. Clique em **Create flow** -> nomeie como **`GM-Erro-Generico`**.
2. Adicione os blocos:
   - **Set contact attributes:** `gm_motivo_transbordo = erro_tecnico`, `gm_resumo = Contingência acionada via GM-Erro-Generico`.
   - **Play prompt:** `"Pedimos desculpas, ocorreu uma instabilidade momentânea no sistema. Tente novamente em instantes."`
   - **Disconnect**.
3. Clique em **Save** e **Publish**.

#### B) Fluxo 2: `GM-Transbordo-N1`
1. Clique em **Create flow** -> nomeie como **`GM-Transbordo-N1`**.
2. Adicione os blocos em sequência:
   - **Set contact attributes:** `gm_fila_destino = Fila-N1-GuiaMedico`.
   - **Set working queue:** selecione **`Fila-N1-GuiaMedico`**.
   - **Check hours of operation:**
     - Ramo **In Hours**: vai para **Play prompt**: `"Estou transferindo você para um atendente da equipe N1 do Guia Médico. As informações sobre sua busca já foram enviadas ao atendente para você não precisar repetir. Por favor, aguarde."` -> **Transfer to queue** -> em caso de erro/capacidade, mensagem amigável e **Disconnect**.
     - Ramo **Out of Hours**: **Play prompt** informando o horário de atendimento e **Disconnect**.
3. Clique em **Save** e **Publish**.

#### C) Fluxo 3: `GM-Entrada-Principal`
1. Clique em **Create flow** -> nomeie como **`GM-Entrada-Principal`**.
2. Adicione os blocos em sequência:
   - **Set logging behavior:** `Enabled`.
   - **Set voice:** Idioma **Portuguese (Brazil)**, Voz **Camila (Neural)**.
   - **(Opcional Q in Connect):** Arraste o bloco **Amazon Q in Connect** e selecione o domínio criado na Fase 4.
   - **Check contact attributes:** verifique `System -> Channel`:
     - Se `VOICE`: **Set contact attributes** `gm_canal = VOICE`, `gm_origem = telefone`.
     - Se `CHAT` (ou padrão): **Set contact attributes** `gm_canal = CHAT`, `gm_origem = landing`.
   - **Play prompt (Boas-vindas e Aviso):**
     `"Olá! Bem-vindo ao Guia Médico VidaPlena. Aviso importante: este é um ambiente educacional com dados cem por cento simulados."`
   - **Get customer input (Amazon Lex):**
     - Prompt: `"Como posso ajudar? Você pode buscar uma especialidade médica na sua cidade, agendar uma consulta ou pedir para falar com um atendente."`
     - Bot: selecione **`GuiaMedicoBot`** e seu Alias.
     - Intents a mapear na saída: `ConsultarEspecialidade`, `BuscarPorLocalidade`, `AgendarConsulta`, `AtendenteHumano`.
   - **Roteamento pós-Lex:**
     - Em `AgendarConsulta`: **Play prompt** de despedida (`"Obrigado por utilizar o Guia Médico VidaPlena. Tenha um ótimo dia!"`) -> **Disconnect**.
     - Em `ConsultarEspecialidade` e `BuscarPorLocalidade`: verifique com **Check contact attributes** se `Lex.SessionAttributes -> gm_motivo_transbordo` existe (ex.: `sem_especialista_na_cidade`). Se existir, vá para o bloco de sincronização de atributos e transbordo; se não, retorne ao bloco **Get customer input** para o beneficiário continuar a conversa (por exemplo, agendar a consulta após ver os médicos!).
     - Em `AtendenteHumano`, `Default` (Fallback) ou `Error`: passe por um bloco **Set contact attributes** copiando os atributos da sessão do Lex para atributos de contato do Connect:
       - `gm_intencao` = `$.Lex.IntentName`
       - `gm_especialidade` = `$.Lex.SessionAttributes.gm_especialidade`
       - `gm_cidade` = `$.Lex.SessionAttributes.gm_cidade`
       - `gm_resumo` = `$.Lex.SessionAttributes.gm_resumo`
       - `gm_motivo_transbordo` = `$.Lex.SessionAttributes.gm_motivo_transbordo` (ou `pedido_humano` / `nao_entendido`)
     - Conecte esse bloco a **Transfer to flow** -> selecione **`GM-Transbordo-N1`**.
3. Clique em **Save** e **Publish**.
   - 📸 **Print de Evidência 03:** Salve o print do fluxo publicado como `docs/img/03-contact-flow-principal.png`.

---

## Fase 6: Publicar a Landing Page na Vercel e Ligar o Widget

Siga [`docs/landing-hospedagem.md`](landing-hospedagem.md):
1. Faça o deploy inicial na Vercel (gerando `https://<SEU_PROJETO>.vercel.app`).
2. No painel do Amazon Connect -> **Channels -> Communications widgets -> Add communication widget**:
   - **Name:** `Widget-GuiaMedico`
   - **Chat contact flow:** `GM-Entrada-Principal`
   - **Allowed domains:** adicione `https://<SEU_PROJETO>.vercel.app`
3. Copie o snippet gerado para `landing/widget-snippet.local.html`, rode `python scripts/injetar_widget.py`, atualize o deploy na Vercel (`npx vercel --prod`) e reverta o placeholder local (`git checkout -- landing/index.html`).

---

## Fase 7: Dashboard Nativo de Métricas no Amazon Connect

1. No painel do Amazon Connect, acesse **Analytics and optimization -> Real-time metrics** (Métricas em tempo real) -> **Queues**.
2. Em paralelo, abra **Analytics and optimization -> Historical metrics** (ou **Dashboards and reports**).
3. Configure a visualização para exibir na mesma tela:
   - **Fila:** `Fila-N1-GuiaMedico` (agrupado por **Channel**: `Voice` e `Chat`).
   - **Métricas selecionadas (Ícone de engrenagem -> Metrics):**
     - `Contacts handled` (Volume de contatos atendidos)
     - `Contacts incoming` (Volume de contatos recebidos)
     - `Average handle time` (**TMA** — Tempo Médio de Atendimento)
     - `Contacts abandoned` (Contatos abandonados)
     - `Contacts transferred out` / `Contacts queued` (Taxa/volume de transbordo para a fila N1)
4. Salve o relatório com o nome **`Dashboard-GuiaMedico-Case1`**.
   - 📸 **Print de Evidência 06:** Após executar os testes da seção `docs/03-testes-e-evidencias.md`, capture o print do dashboard populado como `docs/img/06-dashboard-metricas.png`.
