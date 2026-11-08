# Regras do projeto: Guia Médico Amazon Connect

## Contexto
Case 1 do curso Amazon Connect (Escola da Nuvem). Operadora de saúde, jornada de pós-venda, canais chat online e voz, complexidade básica-média.

## Arquitetura de referência
Landing (Vercel HTTPS) com widget de chat e voz WebRTC do Amazon Connect, e telefone, entrando no Amazon Connect, que chama um contact flow, que chama um bot Lex (pt-BR), que chama uma Lambda, que consulta JSON no S3 e o Amazon Q in Connect. Transbordo para a fila N1 com atributos do contato.

## Regras permanentes
- Idioma: toda comunicação, documentação e textos de usuário em **português do Brasil**. Código e nomes técnicos em inglês quando for convenção.
- **Segurança:** nunca escrever IDs de conta, ARNs reais, chaves, tokens ou IDs reais do widget. Usar placeholders e arquivos `.example`.
- **Dados:** somente dados simulados. Nunca dados pessoais ou de saúde reais.
- **IAM:** menor privilégio. Sem `*` em Resource quando for possível restringir.
- **Região:** não assumir. Ler de variável de ambiente `AWS_REGION` e documentar a região usada.
- **Custo:** preferir serverless e recursos que escalam a zero. Documentar o que deve ser desligado após os testes.
- **Idoso na voz:** frases curtas, confirmação do que foi entendido, poucas opções por vez, saída para humano sempre disponível.
- Commits pequenos e por etapa. Não commitar sem eu pedir.
- Se algo depender de configuração no console, gerar passo a passo em `docs/` e não fingir que é código.
- Se não tiver certeza de que um recurso existe na região ou na versão atual do serviço, dizer isso em vez de afirmar.
