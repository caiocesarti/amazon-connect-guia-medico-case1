# Passo a Passo de Console: Bot Amazon Lex V2 (`GuiaMedicoBot`)

Este guia orienta a construção, teste e associação do bot **`GuiaMedicoBot`** no console do **Amazon Lex V2**, seguindo o contrato definido em [`lex/intents.md`](../lex/intents.md) e [`lex/slot-types.json`](../lex/slot-types.json).

---

## Pré-requisitos
- Estar autenticado no console da AWS na **mesma região** da instância do Amazon Connect (recomendado: **`us-east-1` — N. Virginia**).
- Ter os arquivos [`lex/slot-types.json`](../lex/slot-types.json) e [`lex/intents.md`](../lex/intents.md) abertos para copiar valores e falas de exemplo.

> ⚡ **Opção Rápida — Importar o Bot Pronto via ZIP (`LexJson`):**
> O repositório inclui o pacote oficial de importação [`lex/GuiaMedicoBot-LexV2-Import.zip`](../lex/GuiaMedicoBot-LexV2-Import.zip) (gerado por `python scripts/gerar_lex_import_zip.py`).
> 1. No console do **Amazon Lex V2 -> Bots**, clique em **Actions -> Import**.
> 2. **Bot name:** `GuiaMedicoBot` | **Input file:** selecione [`lex/GuiaMedicoBot-LexV2-Import.zip`](../lex/GuiaMedicoBot-LexV2-Import.zip).
> 3. **IAM permissions:** *Create a role with basic Amazon Lex permissions* | **COPPA:** `No` -> **Import**.
> 4. Após importar, pule direto para o **Passo 5 (Build)** e **Passo 6 (Vincular a Lambda no Alias e associar ao Connect)**!

---

## Passo 1: Criar o Bot no Amazon Lex V2

1. No console da AWS, pesquise por **Amazon Lex** e acesse a interface **V2** (*Bots*).
2. Clique no botão laranja **Create bot**.
3. Em **Creation method**, selecione **Create a blank bot**.
4. Em **Bot configuration**:
   - **Bot name:** `GuiaMedicoBot`
   - **Description:** `Bot omnichannel (Chat + Voz) do Guia Médico — Case 1 Amazon Connect`
5. Em **IAM permissions**:
   - Selecione **Create a role with basic Amazon Lex permissions**.
6. Em **Children's Online Privacy Protection Act (COPPA)**:
   - Selecione **No**.
7. Em **Idle session timeout**:
   - Mantenha **5 minutes** (`300` segundos).
8. Clique em **Next**.

---

## Passo 2: Configurar o Idioma (`pt_BR`) e Voz para Público Idoso

1. Na tela **Add language to bot**:
   - **Language:** selecione **Portuguese (BR) — `pt_BR`**.
   - **Voice interaction:** selecione a voz neural **Camila** (ou **Vitória**) — *vozes neurais com dicção clara e natural, ideais para o público idoso*.
   - **Intent classification confidence score threshold:** defina **`0.40`**.
2. Clique em **Done**.

---

## Passo 3: Criar os Custom Slot Types (`Especialidade` e `Cidade`)

No menu lateral esquerdo do idioma **Portuguese (BR)**, clique em **Slot types** -> **Add slot type** -> **Add blank slot type**.

### 3.1. Slot Type: `Especialidade`
1. **Slot type name:** `Especialidade`
2. **Slot value resolution:** selecione **Restrict to slot values** (*`TOP_RESOLUTION` — garante que sinônimos como "coração" sejam normalizados para `cardiologia`*).
3. Adicione os **7 valores canônicos e seus sinônimos** conforme [`lex/slot-types.json`](../lex/slot-types.json):
   - `cardiologia` -> Sinônimos: `cardiologista`, `médico do coração`, `medico do coracao`, `coração`, `coracao`, `doutor do coração`, `pressão alta`, `cardio`
   - `ortopedia` -> Sinônimos: `ortopedista`, `médico de ossos`, `medico de ossos`, `ossos`, `joelho`, `dor no joelho`, `coluna`, `dor nas costas`, `ombro`, `traumatologista`
   - `dermatologia` -> Sinônimos: `dermatologista`, `médico de pele`, `medico de pele`, `pele`, `mancha na pele`, `alergia na pele`, `dermato`
   - `pediatria` -> Sinônimos: `pediatra`, `médico de criança`, `medico de crianca`, `criança`, `crianca`, `infantil`, `neto`, `filho`
   - `ginecologia` -> Sinônimos: `ginecologista`, `saúde da mulher`, `saude da mulher`, `gineco`, `preventivo`
   - `oftalmologia` -> Sinônimos: `oftalmologista`, `médico de vista`, `medico de vista`, `vista`, `olhos`, `oculista`, `óculos`, `catarata`, `oftalmo`
   - `clinica geral` -> Sinônimos: `clínica geral`, `clínico geral`, `clinico geral`, `clínico`, `clinico`, `médico geral`, `medico geral`, `check-up`, `checkup`, `consulta de rotina`
4. Clique em **Save slot type**.

### 3.2. Slot Type: `Cidade`
1. Volte em **Slot types** -> **Add slot type** -> **Add blank slot type**.
2. **Slot type name:** `Cidade`
3. **Slot value resolution:** selecione **Restrict to slot values** (`TOP_RESOLUTION`).
4. Adicione as **6 cidades e seus sinônimos** conforme [`lex/slot-types.json`](../lex/slot-types.json):
   - `Salvador` -> Sinônimos: `salvador`, `capital da bahia`, `ssa`, `salvador bahia`, `salvador ba`
   - `Lauro de Freitas` -> Sinônimos: `lauro de freitas`, `lauro`, `vilas do atlantico`, `vilas do atlântico`, `lauro de freitas ba`
   - `Feira de Santana` -> Sinônimos: `feira de santana`, `feira`, `feira ba`, `feira de santana bahia`
   - `São Paulo` -> Sinônimos: `sao paulo`, `são paulo`, `sp capital`, `sampa`, `sao paulo capital`, `paulista`
   - `Osasco` -> Sinônimos: `osasco`, `osasco sp`, `centro de osasco`
   - `Carapicuíba` -> Sinônimos: `carapicuiba`, `carapicuíba`, `carapicuiba sp`
5. Clique em **Save slot type**.

---

## Passo 4: Configurar as Intenções (`Intents`)

No menu lateral esquerdo, clique em **Intents**.

### 4.1. Intenção 1: `ConsultarEspecialidade`
*(Você pode renomear a `NewIntent` criada por padrão ou clicar em **Add intent** -> **Add empty intent**)*
1. **Intent name:** `ConsultarEspecialidade`
2. **Sample utterances:** cole as 10 falas da seção 3.1 de [`lex/intents.md`](../lex/intents.md), por exemplo:
   - `preciso de um {especialidade}`
   - `quero consultar com {especialidade}`
   - `quero marcar com médico do {especialidade}`
   - `tem {especialidade} no plano`
   - `estou com dor no {especialidade}`
3. **Slots:** clique em **Add slot**:
   - **Name:** `especialidade`
   - **Slot type:** `Especialidade`
   - **Prompts:** `Qual especialidade médica você procura? Por exemplo: cardiologia, ortopedia ou clínica geral.`
4. **Fulfillment:** expanda **Fulfillment** -> clique em **Advanced options** -> marque **Use a Lambda function for fulfillment** *(será conectada no alias na Etapa 4)*.
5. Clique em **Save intent**.

### 4.2. Intenção 2: `BuscarPorLocalidade`
1. Clique em **Add intent** -> **Add empty intent**.
2. **Intent name:** `BuscarPorLocalidade`
3. **Sample utterances:** cole as falas da seção 3.2 de [`lex/intents.md`](../lex/intents.md), por exemplo:
   - `{especialidade} em {cidade}`
   - `tem {especialidade} em {cidade}`
   - `procuro {especialidade} perto de {cidade}`
   - `quero um médico de {especialidade} na cidade de {cidade}`
   - `onde tem {especialidade} em {cidade}`
4. **Slots (adicione nesta ordem):**
   - Slot 1:
     - **Name:** `especialidade` | **Slot type:** `Especialidade`
     - **Prompt:** `Qual especialidade médica você precisa? Por exemplo, cardiologia ou ortopedia.`
   - Slot 2:
     - **Name:** `cidade` | **Slot type:** `Cidade`
     - **Prompt:** `Para qual cidade você quer buscar atendimento em {especialidade}?`
5. **Fulfillment:** em **Advanced options**, marque **Use a Lambda function for fulfillment**.
6. Clique em **Save intent**.

### 4.3. Intenção 3: `AgendarConsulta`
1. Clique em **Add intent** -> **Add empty intent**.
2. **Intent name:** `AgendarConsulta`
3. **Sample utterances:** cole as falas da seção 3.3 de [`lex/intents.md`](../lex/intents.md), por exemplo:
   - `quero agendar consulta`
   - `quero marcar consulta de {especialidade} em {cidade}`
   - `agendar com {profissional_id} no dia {data} às {horario}`
   - `marcar consulta para {data} às {horario}`
4. **Slots (adicione nesta ordem):**
   - `especialidade` (`Especialidade`) -> Prompt: `Para qual especialidade será a consulta?`
   - `cidade` (`Cidade`) -> Prompt: `Em qual cidade será o atendimento?`
   - `profissional_id` (`AMAZON.AlphaNumeric`) -> Prompt: `Com qual profissional você prefere agendar? Você pode dizer o código, como esp-001.`
   - `data` (`AMAZON.Date`) -> Prompt: `Para qual dia você gostaria de marcar? Por exemplo, 10 de novembro.`
   - `horario` (`AMAZON.Time`) -> Prompt: `Em qual horário você prefere? Por exemplo, às 09:00.`
5. **Confirmation prompt (Obrigatório para Acessibilidade/Idoso):**
   - Ative **Confirmation prompt**:
     - **Confirmation prompt:** `Vamos confirmar os dados com calma: você confirma o agendamento de {especialidade} em {cidade}, com o profissional {profissional_id}, para o dia {data} às {horario}? Diga sim para confirmar ou não para alterar.`
     - **Decline response:** `Tudo bem, não concluí o agendamento. Se preferir escolher outro horário ou falar com um atendente humano, é só me avisar.`
6. **Fulfillment:** em **Advanced options**, marque **Use a Lambda function for fulfillment**.
7. Clique em **Save intent**.

### 4.4. Intenção 4: `AtendenteHumano`
1. Clique em **Add intent** -> **Add empty intent**.
2. **Intent name:** `AtendenteHumano`
3. **Sample utterances:**
   - `quero falar com um atendente`
   - `falar com uma pessoa`
   - `atendente humano`
   - `preciso de ajuda de uma pessoa`
   - `me transfere para o atendente`
   - `atendente`
   - `humano`
4. **Closing response:**
   - Mensagem: `Claro! Vou transferir você agora para um de nossos atendentes. As informações que você já me passou serão encaminhadas para você não precisar repetir.`
5. Clique em **Save intent**.

### 4.5. Revisar `FallbackIntent`
1. Na lista de **Intents**, abra a **`FallbackIntent`** (criada automaticamente).
2. Em **Closing response** (opcional ou tratado pelo Contact Flow), você pode adicionar:
   - `Desculpe, não consegui entender direito. Você pode dizer qual especialidade procura ou pedir para falar com um atendente.`
3. Clique em **Save intent**.

---

## Passo 5: Compilar (`Build`) e Testar as 15 Frases

1. No topo direito do idioma **Portuguese (BR)**, clique no botão **Build**. Aguarde alguns segundos até a mensagem de sucesso.
2. Clique em **Test** para abrir o painel **Testavançado / Test Bot**.
3. Execute as **15 frases de homologação** listadas na seção 4 de [`lex/intents.md`](../lex/intents.md) e clique em **Inspect** para verificar se a intenção e os slots foram extraídos conforme esperado.

> 📸 **EVIDÊNCIA 02 (`docs/img/02-bot-lex-intents.png`):**
> Tire um print da tela do Amazon Lex V2 mostrando a lista de **Intents** (`ConsultarEspecialidade`, `BuscarPorLocalidade`, `AgendarConsulta`, `AtendenteHumano`, `FallbackIntent`) com a janela **Test** aberta ao lado comprovando o reconhecimento de uma frase em `pt_BR`!

---

## Passo 6: Publicar Versão, Alias e Associar ao Amazon Connect

1. No menu lateral esquerdo do Lex V2, clique em **Bot versions** -> **Create version** -> **Create**.
2. Vá em **Aliases** -> clique em **Create alias** (ou use o `TestBotAlias` durante o desenvolvimento):
   - **Alias name:** `Producao`
   - **Associate with a version:** selecione `Version 1`.
   - *(Na Etapa 4, após criar a função AWS Lambda `guia-medico-fulfillment`, volte neste Alias -> clique em **Portuguese (BR)** -> selecione a função Lambda e salve).*
3. **Associar o Bot à Instância do Amazon Connect (`guia-medico-case1`):**
   - Abra o console da AWS -> **Amazon Connect** -> clique no alias da sua instância (`guia-medico-case1`).
   - No menu lateral esquerdo, clique em **Flows** (Fluxos).
   - Role até a seção **Amazon Lex**.
   - Em **Bot**, selecione **`GuiaMedicoBot`** e em **Alias**, selecione **`Producao`** (ou `TestBotAlias`).
   - Clique em **+ Add Amazon Lex Bot**.

---

## Passo 7: Export Sanitizado (Se exportar do Console)

Caso exporte o JSON do bot diretamente do console do Lex V2:
1. Descompacte o arquivo `.zip` gerado pelo Lex.
2. Antes de salvar em `lex/bot-export.json`, substitua qualquer ARN ou ID real por `<ACCOUNT_ID>` e `<BOT_ID>`.
3. Execute obrigatoriamente:
   ```bash
   python scripts/verificar_segredos.py
   ```
