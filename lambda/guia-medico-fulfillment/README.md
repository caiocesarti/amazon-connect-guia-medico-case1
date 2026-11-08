# AWS Lambda de Fulfillment — `guia-medico-fulfillment`

Função AWS Lambda em **Python 3.12** responsável pelo cumprimento (*fulfillment*) das intenções do bot **`GuiaMedicoBot`** (Amazon Lex V2 — `pt_BR`) no **Case 1: Guia Médico via Amazon Connect**.

---

## 1. Arquitetura e Módulos

```text
lambda/guia-medico-fulfillment/
├── handler.py                   # Ponto de entrada (lambda_handler), leitura S3 com cache e roteamento de intents
├── busca.py                     # Funções puras de normalização, sinônimos e filtro de especialistas (máx. 3)
├── interpretacao.py             # Parser tolerante para fala de beneficiário idoso e linguagem natural
├── agendamento.py               # Validação de disponibilidade e geração de protocolo mock (GM-AAAAMMDD-XXXX)
├── respostas.py                 # Construtor de respostas Lex V2 e adaptação de texto Chat vs. Voz (Idoso)
├── guardrails.py                # Segurança clínica: SAMU 192, automedicação, anti-injeção e anti-alucinação
├── guia-medico-fulfillment.zip  # Pacote pré-empacotado para deploy direto (.zip) no console da AWS Lambda
├── iam-policy.example.json      # Política IAM de menor privilégio (sem '*' em Resource)
├── tests/
│   ├── test_busca.py            # Testes unitários de busca, voz e fallback
│   ├── test_agendamento.py      # Testes unitários de agendamento e protocolo
│   ├── test_fluxo_conversa.py   # Testes de conversa multi-turno (Chat e Voz Beneficiário Idoso)
│   ├── test_guardrails.py       # Suíte de segurança clínica e guardrails (32 testes)
│   └── eventos/                 # Payloads JSON de exemplo do Amazon Lex V2
└── README.md
```

---

## 2. Variáveis de Ambiente

Configure na função Lambda (nunca fixe valores reais de bucket no código):

| Variável | Exemplo / Valor | Descrição |
|---|---|---|
| `DATA_BUCKET` | `<BUCKET_NAME>` | Nome do bucket S3 que armazena o dataset simulado |
| `DATA_KEY` | `data/guia-medico.json` | Chave do objeto JSON dentro do bucket S3 |
| `LOG_LEVEL` | `INFO` | Nível de log no CloudWatch (`INFO`, `DEBUG`, `WARNING`, `ERROR`) |

> **Nota para Testes Locais:** Quando `DATA_BUCKET` não está definida (ou começa com `<`), o `handler.py` carrega automaticamente o arquivo local `../../data/guia-medico.json` sem precisar de conexão com a AWS.

---

## 3. Como Executar os Testes Localmente

Na raiz do repositório, execute a suíte com **77 testes automatizados**:

```bash
# Com pytest:
python -m pytest lambda/guia-medico-fulfillment/tests -v
```

---

## 4. Permissões IAM de Menor Privilégio

A role de execução da Lambda (`guia-medico-fulfillment-role`) deve utilizar apenas as permissões descritas em [`iam-policy.example.json`](iam-policy.example.json):
- **`s3:GetObject`** restrito exclusivamente ao ARN do arquivo `arn:aws:s3:::<BUCKET_NAME>/data/guia-medico.json`.
- **`logs:CreateLogGroup`**, **`logs:CreateLogStream`** e **`logs:PutLogEvents`** restritos ao grupo `/aws/lambda/guia-medico-fulfillment:*`.

### Permissão de Recurso (Resource-based Policy) para o Amazon Lex V2

Para permitir que o bot `GuiaMedicoBot` invoque a Lambda (caso não seja adicionada automaticamente pelo console do Lex ao associar a Lambda ao Alias), utilize:

```bash
aws lambda add-permission \
  --function-name guia-medico-fulfillment \
  --statement-id LexV2InvokeGuiaMedico \
  --action lambda:InvokeFunction \
  --principal lexv2.amazonaws.com \
  --source-arn "arn:aws:lex:<REGION>:<ACCOUNT_ID>:bot-alias/<BOT_ID>/<BOT_ALIAS_ID>"
```

---

## 5. Passo a Passo de Implantação no Console AWS

1. **Upload do Dataset no S3:**
   - Crie (ou utilize) um bucket S3 privado na mesma região (`AWS_REGION`, ex.: `us-east-1`).
   - Crie a pasta `data/` e faça upload do arquivo `data/guia-medico.json`.
2. **Criar a Função Lambda:**
   - Acesse **AWS Lambda** -> **Create function** -> **Author from scratch**.
   - **Function name:** `guia-medico-fulfillment`
   - **Runtime:** `Python 3.12`
   - **Architecture:** `x86_64` (ou `arm64`)
3. **Subir os Arquivos de Código:**
   - No editor de código da Lambda, clique em **Upload from** -> **.zip file** e envie o pacote pré-empacotado:
     - `guia-medico-fulfillment.zip`
   - *(Ou suba individualmente os 6 arquivos Python: `handler.py`, `busca.py`, `agendamento.py`, `interpretacao.py`, `respostas.py` e `guardrails.py`)*.
   - Em **Runtime settings**, verifique se o **Handler** está configurado como:
     ```text
     handler.lambda_handler
     ```
4. **Configurar Variáveis de Ambiente e Timeout:**
   - Em **Configuration -> Environment variables**, adicione `DATA_BUCKET`, `DATA_KEY=data/guia-medico.json` e `LOG_LEVEL=INFO`.
   - Em **Configuration -> General configuration**, ajuste o **Timeout** para `10 segundos`.
5. **Configurar a Permissão IAM no S3:**
   - Em **Configuration -> Permissions**, clique na Role da Lambda e anexe uma política inline baseando-se em [`iam-policy.example.json`](iam-policy.example.json), substituindo `<BUCKET_NAME>`, `<REGION>` e `<ACCOUNT_ID>`.
6. **Testar no Console da Lambda:**
   - Na aba **Test**, crie um evento de teste colando o conteúdo de [`tests/eventos/buscar_por_localidade.json`](tests/eventos/buscar_por_localidade.json) e clique em **Test**.
7. **Vincular ao Alias do Bot no Amazon Lex V2:**
   - No console do **Amazon Lex V2** -> bot **`GuiaMedicoBot`** -> **Aliases** -> **`Producao`** (ou `TestBotAlias`) -> clique no idioma **Portuguese (BR)**.
   - Selecione a função Lambda `guia-medico-fulfillment` e a versão `$LATEST`, e clique em **Save**.
