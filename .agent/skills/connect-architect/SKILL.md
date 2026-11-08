---
name: connect-architect
description: Use ao planejar, revisar ou documentar a arquitetura do projeto Guia Médico no Amazon Connect (instância, contact flows, filas, Lex, Q in Connect, transbordo, métricas). Dá o fluxo de decisão, convenções de nome e checklist de revisão.
---

# Arquiteto Amazon Connect

## Quando usar
Qualquer decisão sobre instância, filas, contact flows, integração com Lex e Q in Connect, transbordo ou métricas.

## Convenções de nome
- Instância: `guia-medico-<sufixo>` (sufixo definido pelo aluno)
- Fila: `Fila-N1-GuiaMedico`
- Flows: `GM-Entrada-Principal`, `GM-Transbordo-N1`, `GM-Erro-Generico`
- Bot Lex: `GuiaMedicoBot`
- Atributos do contato (prefixo `gm_`): `gm_canal`, `gm_intencao`, `gm_especialidade`, `gm_cidade`, `gm_resumo`, `gm_motivo_transbordo`

## Fluxo principal (contact flow)
1. Definir idioma pt-BR e voz Polly pt-BR.
2. Registrar `gm_canal` (voz ou chat).
3. Mensagem de boas-vindas curta, com aviso de privacidade e de que os dados são simulados.
4. Chamar o bot Lex (texto no chat, fala na voz).
5. Se a intenção foi cumprida: encerrar com resumo e pesquisa opcional.
6. Se fallback, 2 falhas seguidas, ou pedido de atendente: gravar `gm_motivo_transbordo` e `gm_resumo`, e transferir para a fila N1.
7. Fora do horário ou sem agente: mensagem amigável e encerramento.

## Transbordo com contexto
Os atributos do contato devem ser gravados **antes** da transferência. No CCP do agente, validar que aparecem. Se o ambiente permitir, exibir resumo no painel do agente.

## Q in Connect
Alimentar com documentos do Guia Médico (derivados do JSON). Verificar disponibilidade na região escolhida. Se indisponível, documentar e usar a Lambda como fonte principal, mantendo o passo a passo da integração para o entregável.

## Métricas (dashboard)
Mostrar ao menos: volume de contatos por canal e por fila, tempo médio de atendimento (TMA), contatos abandonados e taxa de transbordo. Usar relatórios nativos do Connect e registrar prints.

## Checklist de revisão
- [ ] Idioma pt-BR em flow, bot e voz
- [ ] Tratamento de erro em todo ramo que chama Lambda ou Lex
- [ ] Atributos gravados antes do transbordo
- [ ] Horário de funcionamento e fila configurados
- [ ] Nenhum ID real ou ARN em arquivos do repositório
- [ ] Passo a passo de console documentado em `docs/`
