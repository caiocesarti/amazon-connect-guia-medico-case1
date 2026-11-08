---
name: landing-widget
description: Use para criar a landing page estática do Guia Médico com o widget de chat do Amazon Connect, hospedada na Vercel. Cobre layout acessível, placeholder do snippet, domínios permitidos, Security Headers e orientações de voz.
---

# Landing page + widget do Connect

## Stack
HTML, CSS e JavaScript puros em `landing/` (sem build). Se o grupo preferir, pode virar um export estático de Next.js depois.

## Conteúdo
1. Hero: "Encontre seu especialista e agende sua consulta" com botão para abrir o chat.
2. Como funciona (3 passos): buscar especialista, escolher horário, falar com atendente se precisar.
3. Seção "Prefere falar?" com instrução do canal de voz (número de telefone **placeholder** ou chamada pelo navegador, se habilitada).
4. Aviso: "Ambiente de demonstração. Todos os dados são fictícios. A conversa pode ser registrada para fins de avaliação."
5. Rodapé com créditos do curso.

## Acessibilidade (público idoso)
- Fonte base 18px ou maior, contraste alto, botões grandes, foco visível.
- Navegação por teclado e rótulos `aria-*` nos controles.
- Linguagem simples e frases curtas.
- Respeitar `prefers-reduced-motion` e tema claro e escuro.

## Widget
- O snippet real é gerado no console do Connect (Channels, Communications widget). **Nunca commitar o snippet real.**
- Criar `landing/widget-snippet.example.html` com placeholders (`<INSTANCE_ID>`, `<WIDGET_ID>`, `<REGION>`) e `landing/widget-snippet.local.html` no `.gitignore` para o snippet verdadeiro.
- Um script simples (`scripts/injetar-widget.sh`) pode montar o `index.html` final a partir do snippet local, somente na máquina de quem publica.
- O domínio da landing (Vercel ou próprio) deve estar na lista de **domínios permitidos** do widget, senão ele não carrega.
- Segurança do widget por JWT: não ativar na demo, mas documentar como seria em produção.
- Opcional: enviar atributo de contato `gm_origem = landing`.

## Hospedagem
- Vercel com HTTPS obrigatório, `vercel.json` com `outputDirectory: "landing"`, injeção via `CONNECT_WIDGET_SNIPPET` e cabeçalhos de segurança HTTP.
- Passo a passo em `docs/landing-hospedagem.md` com marcadores de print.

## Testes
Abrir pela URL HTTPS (não por arquivo local), validar o widget, testar no celular e conferir o Lighthouse (acessibilidade acima de 90).
