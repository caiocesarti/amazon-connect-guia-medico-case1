---
name: guia-medico-dataset
description: Use para gerar ou alterar o dataset simulado do Guia Médico (especialistas, cidades, endereços, disponibilidade) e os documentos derivados para o Amazon Q in Connect. Garante esquema consistente e dados 100% fictícios.
---

# Dataset simulado do Guia Médico

## Regras
- **Tudo fictício.** Nomes, CRMs, telefones e endereços inventados. Telefones no formato `(00) 0000-0000`. CRM no formato `CRM-UF 00000` com números claramente falsos. Nenhum endereço real de clínica.
- Entre 25 e 40 especialistas, cobrindo no mínimo: cardiologia, ortopedia, dermatologia, pediatria, ginecologia, oftalmologia, clínica geral.
- Cidades de exemplo: Salvador (BA), Lauro de Freitas (BA), Feira de Santana (BA), São Paulo (SP), Osasco (SP), Carapicuíba (SP). Ao menos 2 especialistas por cidade, e cardiologia e ortopedia em várias cidades, porque são os cenários do case.
- Incluir casos de borda: especialidade sem profissional em uma cidade, e cidade com um único profissional.

## Esquema (`data/guia-medico.json`)
```json
{
  "versao": "1.0",
  "aviso": "Dados simulados para fins educacionais",
  "especialistas": [
    {
      "id": "esp-001",
      "nome": "Dra. Nome Fictício",
      "especialidade": "cardiologia",
      "especialidade_norm": "cardiologia",
      "cidade": "Salvador",
      "cidade_norm": "salvador",
      "uf": "BA",
      "endereco": "Rua Exemplo, 100, Bairro Fictício",
      "telefone": "(00) 0000-0000",
      "disponibilidade": [
        { "data": "2026-11-10", "horarios": ["09:00", "10:30", "14:00"] }
      ],
      "aceita_novos_pacientes": true
    }
  ]
}
```

## Convenções
- Campos `*_norm` em minúsculas e sem acento para o match; manter o texto original para exibição.
- Datas em ISO 8601 e horários `HH:MM`.
- Disponibilidade sempre no futuro em relação à data de geração. Documentar como regenerar.

## Derivados para o Q in Connect
Gerar `data/q-in-connect/` com um arquivo de texto por especialidade, em linguagem natural, por exemplo: "Cardiologistas em Salvador: Dra. X, endereço Y, horários Z". Uma frase por profissional.

## Validação
Criar `scripts/validar_dataset.py` que verifica campos obrigatórios, IDs únicos, formato de data e hora, e imprime um resumo (total por especialidade e por cidade).
