---
name: lex-bot-ptbr
description: Use para especificar o bot Amazon Lex V2 em pt-BR do Guia Médico: intenções ConsultarEspecialidade, BuscarPorLocalidade e AgendarConsulta, slots, falas de exemplo, prompts para voz com público idoso, confirmação e fallback para transbordo.
---

# Bot Lex pt-BR: GuiaMedicoBot

## Princípios
- Locale **pt_BR**. Falas naturais, sem comandos de menu.
- Voz para idosos: respostas curtas, uma pergunta por vez, confirmação do entendido, ritmo calmo.
- Sempre permitir "falar com atendente" (intent de escape que leva ao transbordo).

## Intenções e slots

### ConsultarEspecialidade
Objetivo: descobrir qual especialidade o beneficiário precisa.
- Slot: `especialidade` (custom slot type `Especialidade`, com sinônimos: "coração" para cardiologia, "ossos" ou "joelho" para ortopedia, "pele" para dermatologia)
- Falas de exemplo: "preciso de um cardiologista", "quero marcar com médico do coração", "tem ortopedista?", "estou com dor no joelho"

### BuscarPorLocalidade
Objetivo: listar profissionais da especialidade na cidade.
- Slots: `especialidade`, `cidade` (custom slot type `Cidade`)
- Falas de exemplo: "cardiologista em Salvador", "tem ortopedista em Osasco?", "procuro dermatologista perto de Lauro de Freitas"
- Cumprimento: chamar a Lambda de busca; responder com **no máximo 3** opções (nome, endereço, próxima disponibilidade).

### AgendarConsulta
Objetivo: escolher um profissional e um horário e confirmar.
- Slots: `profissional_id`, `data`, `horario`
- Confirmação explícita antes de agendar: "Confirma consulta com a Dra. X, dia 10 de novembro, às 9 horas?"
- Cumprimento: Lambda de agendamento mock; devolver um código de protocolo fictício.

### AtendenteHumano
Falas: "quero falar com uma pessoa", "atendente", "humano". Ação: sinalizar transbordo.

### FallbackIntent
Duas falhas seguidas levam ao transbordo, com `gm_motivo_transbordo = "nao_entendido"`.

## Respostas
- Chat: texto com lista curta. Voz: frases sem listas longas, números por extenso, horários falados ("nove horas").
- Mensagens de erro humanas: "Não consegui entender. Pode repetir de outro jeito?"

## Entregáveis desta skill
- `lex/intents.md` com tabela de intenções, slots, falas de exemplo e respostas
- `lex/slot-types.json` com os valores e sinônimos
- `docs/lex-passo-a-passo.md` com o passo a passo de console e marcadores de print
- Se possível, export do bot em `lex/bot-export.json` (sem IDs ou ARNs reais)

## Testes
Listar 15 falas de teste (5 por intenção) e o resultado esperado de cada uma, incluindo erros de digitação e fala informal.
