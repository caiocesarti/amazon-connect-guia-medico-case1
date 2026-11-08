# Especificação Conversacional — Bot Amazon Lex V2 (`GuiaMedicoBot`)

## 1. Visão Geral e Princípios de Design

- **Nome do Bot:** `GuiaMedicoBot`
- **Idioma (Locale):** `pt_BR` (Português do Brasil)
- **Voz Neural Recomendada (Amazon Polly):** `Camila` (Neural) ou `Vitória` (Neural)
- **Limiar de Confiança NLU (`nluConfidenceThreshold`):** `0.40`
- **Público-Alvo:** Beneficiários da operadora de saúde, com atenção especial à **acessibilidade para idosos no canal de voz**:
  - Frases curtas e diretas (sem menus numéricos longos).
  - Uma pergunta por vez para não sobrecarregar a memória de trabalho.
  - Confirmação explícita do que foi compreendido antes de efetivar agendamentos.
  - Reconhecimento de termos populares ("médico do coração", "dor no joelho", "médico de vista").
  - Saída imediata para atendente humano a qualquer momento.

---

## 2. Matriz Resumo de Intenções e Slots

| Intenção (`Intent`) | Objetivo | Slots Obrigatórios (em ordem) | Confirmação Explícita? | Fulfillment (Lambda)? | Ação no Contact Flow após retorno |
|---|---|---|---|---|---|
| `ConsultarEspecialidade` | Identificar qual especialidade médica o beneficiário procura e orientar o próximo passo | `especialidade` (`Especialidade`) | Não | Sim (`codeHook`) | Mantém conversa ou encadeia busca por cidade |
| `BuscarPorLocalidade` | Listar até 3 especialistas credenciados na especialidade e cidade informadas | 1. `especialidade` (`Especialidade`)<br>2. `cidade` (`Cidade`) | Não | Sim (`codeHook`) | Exibe/fala opções e oferece agendamento ou encerramento |
| `AgendarConsulta` | Agendar (mock) consulta com profissional em data e horário escolhidos e gerar protocolo | 1. `especialidade` (`Especialidade`)<br>2. `cidade` (`Cidade`)<br>3. `profissional_id` (`AMAZON.AlphaNumeric`)<br>4. `data` (`AMAZON.Date`)<br>5. `horario` (`AMAZON.Time`) | **Sim** (Obrigatória antes do agendamento) | Sim (`codeHook`) | Informa protocolo fictício, grava `gm_resumo` e encerra |
| `AtendenteHumano` | Transferir imediatamente para um atendente humano da fila N1 | Nenhum | Não | Não (ou marca atributo) | Define `gm_motivo_transbordo = "pedido_humano"` e transfere para `Fila-N1-GuiaMedico` |
| `FallbackIntent` | Tratar falas não compreendidas pelo modelo NLU | Nenhum | Não | Opcional | Após 2 falhas seguidas, define `gm_motivo_transbordo = "nao_entendido"` e transfere para `Fila-N1-GuiaMedico` |

---

## 3. Detalhamento das Intenções

### 3.1. `ConsultarEspecialidade`

**Objetivo:** Descobrir qual especialidade o beneficiário precisa quando ele ainda não informou a cidade ou quando descreve apenas o sintoma/área médica.

#### Slots
| Nome do Slot | Tipo (`Slot Type`) | Obrigatório | Prompt de Elicitação (Voz / Chat) |
|---|---|---|---|
| `especialidade` | `Especialidade` | Sim | *"Qual especialidade médica você procura? Por exemplo: cardiologia, ortopedia ou clínica geral."* |

#### Falas de Exemplo (`Sample Utterances`)
1. `preciso de um {especialidade}`
2. `quero consultar com {especialidade}`
3. `quero marcar com médico do {especialidade}`
4. `tem {especialidade} no plano`
5. `estou procurando {especialidade}`
6. `estou com dor no {especialidade}`
7. `preciso passar no médico de {especialidade}`
8. `quais especialidades vocês atendem`
9. `quero saber se tem {especialidade}`
10. `preciso fazer uma consulta de {especialidade}`

#### Resposta de Cumprimento (via Lambda)
- **Chat:** *"Encontramos atendimento para **{especialidade}** na nossa rede. Em qual cidade você deseja buscar? Atendemos em Salvador, Lauro de Freitas, Feira de Santana, São Paulo, Osasco e Carapicuíba."*
- **Voz (Idoso):** *"Certo, você procura atendimento em {especialidade}. Em qual cidade você mora ou prefere ser atendido?"*

---

### 3.2. `BuscarPorLocalidade`

**Objetivo:** Listar os especialistas disponíveis de uma especialidade em uma cidade específica (limitado a **no máximo 3 opções** para não confundir o beneficiário).

#### Slots
| Ordem | Nome do Slot | Tipo (`Slot Type`) | Obrigatório | Prompt de Elicitação (Voz / Chat) |
|---|---|---|---|---|
| 1 | `especialidade` | `Especialidade` | Sim | *"Qual especialidade médica você precisa? Por exemplo, cardiologia ou ortopedia."* |
| 2 | `cidade` | `Cidade` | Sim | *"Para qual cidade você quer buscar atendimento em {especialidade}?"* |

#### Falas de Exemplo (`Sample Utterances`)
1. `{especialidade} em {cidade}`
2. `tem {especialidade} em {cidade}`
3. `procuro {especialidade} perto de {cidade}`
4. `quero um médico de {especialidade} na cidade de {cidade}`
5. `onde tem {especialidade} em {cidade}`
6. `quais médicos de {especialidade} atendem em {cidade}`
7. `buscar {especialidade} em {cidade}`
8. `preciso de {especialidade} em {cidade}`
9. `médico do {especialidade} em {cidade}`
10. `buscar médicos em {cidade}`

#### Resposta de Cumprimento (via Lambda)
- **Quando há médicos disponíveis (máx. 3):**
  - **Chat:**
    *"Encontrei X opção(ões) de **{especialidade}** em **{cidade}**:*
    *1. **Dra. Mariana Rios Fictícia** (ID: `esp-001`) — Av. Tancredo Neves, 1000, Caminho das Árvores. Próximo horário: 2026-11-10 às 08:30.*
    *2. **Dr. Carlos Eduardo Fictício** (ID: `esp-002`) — Rua Miguel Calmon, 50, Comércio. Próximo horário: 2026-11-11 às 09:00.*
    *Deseja agendar com algum deles?"*
  - **Voz (Idoso):**
    *"Em {cidade}, para {especialidade}, temos a Doutora Mariana Rios Fictícia, na Avenida Tancredo Neves, com vaga no dia dez de novembro, às oito e trinta da manhã. Também temos o Doutor Carlos Eduardo Fictício, no bairro Comércio, no dia onze de novembro, às nove horas da manhã. Você gostaria de agendar com algum deles?"*
- **Quando não há médico da especialidade na cidade (Caso de borda):**
  - **Chat / Voz:** *"No momento não temos especialistas de {especialidade} cadastrados diretamente em {cidade}. Posso verificar em uma cidade vizinha ou transferir você para um atendente humano ajudar?"*

---

### 3.3. `AgendarConsulta`

**Objetivo:** Realizar o agendamento simulado (mock) de uma consulta, exigindo confirmação explícita antes de concluir e gerando um número de protocolo fictício.

#### Slots
| Ordem | Nome do Slot | Tipo (`Slot Type`) | Obrigatório | Prompt de Elicitação (Voz / Chat) |
|---|---|---|---|---|
| 1 | `especialidade` | `Especialidade` | Sim | *"Para qual especialidade será a consulta?"* |
| 2 | `cidade` | `Cidade` | Sim | *"Em qual cidade será o atendimento?"* |
| 3 | `profissional_id` | `AMAZON.AlphaNumeric` | Sim | *"Com qual profissional você prefere agendar? Você pode dizer o nome ou o código, como esp-001."* |
| 4 | `data` | `AMAZON.Date` | Sim | *"Para qual dia você gostaria de marcar? Por exemplo, dez de novembro."* |
| 5 | `horario` | `AMAZON.Time` | Sim | *"Em qual horário você prefere? Por exemplo, às nove horas da manhã."* |

#### Falas de Exemplo (`Sample Utterances`)
1. `quero agendar consulta`
2. `quero marcar consulta de {especialidade} em {cidade}`
3. `agendar com {profissional_id} no dia {data} às {horario}`
4. `marcar consulta para {data} às {horario}`
5. `quero agendar {especialidade} em {cidade} para {data}`
6. `pode marcar com {profissional_id} às {horario}`
7. `agendar horário no guia médico`
8. `reservar consulta com {profissional_id}`
9. `quero confirmar agendamento em {cidade}`
10. `marcar médico de {especialidade} dia {data}`

#### Confirmação Explícita (`Confirmation Prompt`)
- **Prompt de Confirmação:**
  *"Vamos confirmar os dados com calma: você confirma o agendamento de {especialidade} em {cidade}, com o profissional {profissional_id}, para o dia {data} às {horario}? Diga sim para confirmar ou não para alterar."*
- **Resposta de Recusa (`Declination Response`):**
  *"Tudo bem, não concluí o agendamento. Se preferir escolher outro horário ou falar com um atendente humano, é só me avisar."*

#### Resposta de Cumprimento (via Lambda)
- **Chat:** *"Agendamento confirmado (simulação)! Protocolo: **GM-20261110-1042**. Profissional: Dra. Mariana Rios Fictícia (Cardiologia) em Salvador/BA, dia 2026-11-10 às 08:30. Endereço: Av. Tancredo Neves, 1000."*
- **Voz (Idoso):** *"Pronto! Sua consulta simulada foi agendada com sucesso. Anote com calma o seu protocolo: G M, dois, zero, dois, seis, um, um, um, zero. A consulta será com a Doutora Mariana Rios Fictícia, no dia dez de novembro, às oito e trinta da manhã. Posso ajudar em mais alguma coisa?"*

---

### 3.4. `AtendenteHumano`

**Objetivo:** Permitir que o beneficiário peça ajuda humana a qualquer instante.

#### Falas de Exemplo (`Sample Utterances`)
1. `quero falar com um atendente`
2. `falar com uma pessoa`
3. `atendente humano`
4. `preciso de ajuda de uma pessoa`
5. `me transfere para o atendente`
6. `quero falar com alguém`
7. `não quero falar com robô`
8. `transferir para atendente`

#### Comportamento
- Define nos atributos de sessão:
  - `gm_intencao = "AtendenteHumano"`
  - `gm_motivo_transbordo = "pedido_humano"`
- **Mensagem antes do transbordo:** *"Claro! Vou transferir você agora para um de nossos atendentes. As informações que você já me passou serão encaminhadas para você não precisar repetir. Só um instante."*

---

### 3.5. `FallbackIntent` (Intenção Padrão do Lex V2)

**Objetivo:** Capturar entradas não compreendidas e evitar que o beneficiário fique preso em loop.

#### Comportamento de Retentativa e Transbordo
- **1ª falha:** *"Desculpe, não consegui entender direito. Você pode dizer qual especialidade médica procura, como cardiologia ou ortopedia, ou pedir para falar com um atendente."*
- **2ª falha seguida:** Encerra a tentativa no bot e aciona o ramo de transbordo no Contact Flow com:
  - `gm_motivo_transbordo = "nao_entendido"`
  - **Mensagem:** *"Para te atender melhor, vou transferir sua ligação para um atendente humano. Por favor, aguarde um momento."*

---

## 4. Bateria de Homologação: 15 Frases de Teste (Incluindo Fala Informal e Erros de Digitação)

Execute estas 15 frases no **Test Bot** do console do Amazon Lex V2 (ou via CLI) antes de publicar a versão:

| # | Frase de Entrada do Usuário | Característica Testada | Intenção Esperada (`Intent`) | Slots Extraídos (`Resolved Value`) | Resultado Esperado |
|---|---|---|---|---|---|
| **01** | `preciso de um cardiologista` | Fala padrão direta | `ConsultarEspecialidade` | `especialidade = "cardiologia"` | Reconhece cardiologia e pergunta a cidade de preferência |
| **02** | `quero marcar com medico do coracao` | Sem acento + termo popular de idoso ("médico do coração") | `ConsultarEspecialidade` | `especialidade = "cardiologia"` | Resolve sinônimo para `cardiologia` e solicita a cidade |
| **03** | `to com muita dor no joelho tem ortopedista?` | Fala informal + sintoma ("dor no joelho") | `ConsultarEspecialidade` | `especialidade = "ortopedia"` | Resolve `ortopedia` e pergunta a cidade de atendimento |
| **04** | `preciso levar meu neto no medico de crianca` | Contexto familiar + sinônimo ("médico de criança") | `ConsultarEspecialidade` | `especialidade = "pediatria"` | Resolve `pediatria` e pergunta em qual cidade deseja buscar |
| **05** | `quero passar num medico de vista urgente` | Sinônimo popular ("médico de vista") | `ConsultarEspecialidade` | `especialidade = "oftalmologia"` | Resolve `oftalmologia` e solicita a cidade |
| **06** | `cardiologista em Salvador` | Busca direta (Especialidade + Cidade) | `BuscarPorLocalidade` | `especialidade = "cardiologia"`, `cidade = "Salvador"` | Retorna os 2 cardiologistas de Salvador (`esp-001` e `esp-002`) |
| **07** | `tem ortopedista em osasco sp?` | Caixa baixa + sigla de estado | `BuscarPorLocalidade` | `especialidade = "ortopedia"`, `cidade = "Osasco"` | Retorna a Dra. Tatiana Bueno Fictícia (`esp-025`) em Osasco |
| **08** | `procuro dermatologista perto de lauro de freitas` | Caso de borda (especialidade sem médico na cidade) | `BuscarPorLocalidade` | `especialidade = "dermatologia"`, `cidade = "Lauro de Freitas"` | Informa educadamente que não há dermatologista em Lauro de Freitas e sugere Salvador ou atendente N1 |
| **09** | `medico de pele em sampa` | Gíria regional ("sampa") + sinônimo ("pele") | `BuscarPorLocalidade` | `especialidade = "dermatologia"`, `cidade = "São Paulo"` | Retorna a Dra. Helena Martins Fictícia (`esp-019`) em São Paulo |
| **10** | `clinico geral em carapicuiba` | Sem acentuação em ambos os slots | `BuscarPorLocalidade` | `especialidade = "clinica geral"`, `cidade = "Carapicuíba"` | Retorna a Dra. Aline Ferraz Fictícia (`esp-030`) em Carapicuíba |
| **11** | `quero agendar cardiologista em salvador` | Início de agendamento parcial (faltam médico/data/hora) | `AgendarConsulta` | `especialidade = "cardiologia"`, `cidade = "Salvador"` | Pergunta um slot faltante por vez (`profissional_id`, depois `data`, depois `horario`) |
| **12** | `agendar com esp-001 no dia 2026-11-10 as 08:30` | Agendamento com código do médico, data e hora | `AgendarConsulta` | `profissional_id = "esp-001"`, `data = "2026-11-10"`, `horario = "08:30"` | Solicita confirmação explícita antes de chamar a Lambda e gera protocolo fictício |
| **13** | `marcar consulta de ortopedia em sao paulo dia 10 de novembro as 10:00` | Datas faladas por extenso ("10 de novembro") | `AgendarConsulta` | `especialidade = "ortopedia"`, `cidade = "São Paulo"`, `data = "2026-11-10"`, `horario = "10:00"` | Elicita `profissional_id` (`esp-018`), pede confirmação e retorna protocolo |
| **14** | `quero falar com uma pessoa de verdade por favor` | Pedido explícito de transbordo humano | `AtendenteHumano` | *(nenhum)* | Grava `gm_motivo_transbordo = "pedido_humano"` e encerra bot para transferir à `Fila-N1-GuiaMedico` |
| **15** | `xpto reembolso boleto segunda via` | Assunto fora do escopo do Guia Médico | `FallbackIntent` | *(nenhum)* | Aciona mensagem de esclarecimento na 1ª vez; se repetido na 2ª vez, transfere para N1 com `gm_motivo_transbordo = "nao_entendido"` |
