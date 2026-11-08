# Guia de Hospedagem da Landing Page e Integração do Widget Amazon Connect

Este documento descreve como publicar a Landing Page acessível do **Guia Médico VidaPlena (`landing/`)** com **HTTPS obrigatório** (requisito do Communications Widget do Amazon Connect) utilizando a **Vercel** (CDN global + HTTPS automático + Security Headers Grade A+ via [`vercel.json`](../vercel.json)).

---

## 1. Visão Geral da Landing Page (`landing/`)

A página foi projetada com estética moderna de operadora de saúde (**VidaPlena Saúde**), fotografias reais e foco rigoroso em **acessibilidade para o público idoso**:
- **Fonte base `>= 18px`** com controles interativos no topo (`A-`, `A`, `A+`) que expandem até `24px`.
- **Alto contraste e Modo Escuro (`data-theme="dark"`)** com persistência em `localStorage`.
- **Navegação por teclado** com `skip-link`, anéis de foco visíveis (`:focus-visible`) e atributos `aria-*`.
- **Diretório interativo dos 30 especialistas simulados** com filtro por especialidade e cidade.
- **Seção dedicada ao Canal de Voz para Idosos** com instruções claras e sem menus numéricos.

---

## 2. Deploy na Vercel (HTTPS Automático + CI/CD Seguro)

O repositório já possui o arquivo [`vercel.json`](../vercel.json) na raiz configurado para compilar o loader externo (`python3 scripts/injetar_widget.py`), servir a pasta `landing/` e aplicar cabeçalhos HTTP de segurança (**Grade A+ no SecurityHeaders.com**).

### 2.1. Publicar na Vercel com Integração GitHub e Variável de Ambiente (Recomendado)
Como o repositório no GitHub deve continuar **Zero-Leak** (sem IDs reais do widget no código versionado):
1. Acesse [vercel.com](https://vercel.com/) e conecte o repositório do GitHub.
2. Em **Project Settings -> Environment Variables**, adicione:
   - **Key:** `CONNECT_WIDGET_SNIPPET`
   - **Value:** *(cole o código completo `<script>...</script>` copiado do console do Amazon Connect)*
   - **Environment:** marque `Production`, `Preview` e `Development`.
3. Dispare o deploy. Durante o build na Vercel, o script `scripts/injetar_widget.py` lê `CONNECT_WIDGET_SNIPPET`, gera o arquivo externo `landing/connect-widget-loader.js` com proteção FinOps (limite de 30 mensagens/visitante e bloqueio de crawlers) e publica sua URL HTTPS:
   - Exemplo: `https://<SEU_PROJETO>.vercel.app`

### 2.2. Como Testar Localmente na Máquina antes do Deploy
1. Crie seu arquivo local ignorado pelo Git:
   ```bash
   cp landing/widget-snippet.example.html landing/widget-snippet.local.html
   ```
2. Cole o snippet real copiado do console do Amazon Connect dentro de `landing/widget-snippet.local.html`.
3. Injete o snippet localmente e inicie o servidor local:
   ```bash
   python scripts/injetar_widget.py
   python -m http.server 8080 --directory landing
   ```
4. Logo após concluir o teste local, restaure o placeholder limpo no seu repositório local para não commitar os IDs:
   ```bash
   git checkout -- landing/index.html
   ```

---

## 3. Configurar o Communications Widget no Console do Amazon Connect

1. Faça login no painel da sua instância do Amazon Connect (`https://<INSTANCE_ALIAS>.my.connect.aws`).
2. No menu lateral esquerdo, acesse **Channels -> Communications widgets** (Canais -> Widgets de comunicação).
3. Clique em **Add communication widget**:
   - **Name:** `WidgetGuiaMedico`
   - **Description:** `Chat online e Voz WebRTC da Landing Page VidaPlena Saúde`
   - **Chat contact flow:** selecione **`GM-Entrada-Principal`**.
   - **Web calling contact flow:** selecione **`GM-Entrada-Principal`**.
4. Em **Customize chat widget**:
   - Configure a cor principal como `#0b4a35` (verde-esmeralda médico acessível WCAG AAA).
5. Em **Widget security (Segurança do Widget)**:
   - **Require JWT for chat widget:** selecione **No** para o ambiente de demonstração educacional.
   - > **Nota Arquitetural (Como seria em Produção Real):** Em produção com dados reais de beneficiários autenticados, ativa-se a validação de **JSON Web Token (JWT)** assinado no backend da operadora (com a chave secreta gerada pelo Connect, expiração curta de até 10 minutos e `sub` do usuário) para impedir abertura não autorizada do widget.
6. Em **Add allowed domains for communication widget (Domínios Permitidos — CRÍTICO):**
   - Adicione a URL exata (com `https://` e sem barra no final) onde sua página está hospedada na Vercel:
     - Na Vercel: `https://<SEU_PROJETO>.vercel.app`
     - Localmente: `http://localhost:8080`
   - *Atenção: Se o domínio não estiver listado aqui, o navegador bloqueará o carregamento do widget por CORS/CSP.*
7. Clique em **Save** e copie o **Widget script (Snippet)** gerado para configurar na variável `CONNECT_WIDGET_SNIPPET` da Vercel (ou em `landing/widget-snippet.local.html`).

---

## 4. Como Testar e Capturar a Evidência

1. Acesse sua URL HTTPS publicada na Vercel (`https://<SEU_PROJETO>.vercel.app`).
2. Teste os botões de acessibilidade no topo (**`A+`** e **`Alto Contraste`**) e o filtro interativo de especialistas.
3. Clique no ícone flutuante do chat do Amazon Connect no canto inferior direito e envie:
   - `"Cardiologista em Salvador"`
4. No Chrome DevTools (**F12 -> Lighthouse**), execute a auditoria de **Accessibility (Acessibilidade)** e confirme nota **acima de 90**.

> 📸 **EVIDÊNCIA (`docs/img/04-chat-cardiologista-salvador.png`):**
> Tire um print da Landing Page aberta na URL HTTPS com o widget do Amazon Connect aberto exibindo a resposta do bot `GuiaMedicoBot`!
