#!/usr/bin/env python3
"""
Gera os documentos derivados em texto puro para a base de conhecimento do Amazon Q in Connect.
Lê data/guia-medico.json e produz arquivos por especialidade em data/q-in-connect/*.txt
"""

import json
import sys
from pathlib import Path
from collections import defaultdict

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ROOT_DIR = Path(__file__).resolve().parent.parent
DATASET_PATH = ROOT_DIR / "data" / "guia-medico.json"
Q_DIR = ROOT_DIR / "data" / "q-in-connect"


def slugify(text: str) -> str:
    substituicoes = {
        "á": "a", "à": "a", "ã": "a", "â": "a",
        "é": "e", "ê": "e",
        "í": "i",
        "ó": "o", "ô": "o", "õ": "o",
        "ú": "u",
        "ç": "c"
    }
    texto = text.lower()
    for k, v in substituicoes.items():
        texto = texto.replace(k, v)
    return texto.replace(" ", "-")


def gerar_documentos_q():
    if not DATASET_PATH.exists():
        print(f"[ERRO] Arquivo não encontrado: {DATASET_PATH}")
        sys.exit(1)

    Q_DIR.mkdir(parents=True, exist_ok=True)

    with open(DATASET_PATH, "r", encoding="utf-8") as f:
        data = json.load(f)

    especialistas = data.get("especialistas", [])
    por_especialidade = defaultdict(list)

    for esp in especialistas:
        por_especialidade[esp["especialidade"]].append(esp)

    print(f"Gerando arquivos para {len(por_especialidade)} especialidades em {Q_DIR}...")

    for esp_nome, lista in por_especialidade.items():
        slug = slugify(esp_nome)
        arquivo_saida = Q_DIR / f"{slug}.txt"

        linhas = [
            f"# Base de Conhecimento Guia Médico - {esp_nome}",
            "",
            f"Este documento reúne os especialistas credenciados em {esp_nome} da rede de saúde simulada.",
            "Informações para consulta rápida e suporte ao atendimento (Amazon Q in Connect):",
            ""
        ]

        # Agrupar por cidade
        por_cidade = defaultdict(list)
        for medico in lista:
            por_cidade[medico["cidade"]].append(medico)

        for cidade, medicos in sorted(por_cidade.items()):
            linhas.append(f"## {esp_nome} em {cidade} ({medicos[0]['uf']})")
            for m in medicos:
                datas_fmt = []
                for d in m.get("disponibilidade", []):
                    hrs = ", ".join(d.get("horarios", []))
                    datas_fmt.append(f"{d['data']} às {hrs}")
                horarios_str = "; ".join(datas_fmt)

                linhas.append(
                    f"- {m['nome']} ({m['crm']}): localizado no endereço {m['endereco']}, "
                    f"cidade de {m['cidade']}-{m['uf']}, telefone de contato {m['telefone']}. "
                    f"Horários disponíveis para agendamento: {horarios_str}."
                )
            linhas.append("")

        linhas.append("### Instruções para o Atendente / Bot:")
        linhas.append(f"- Se o beneficiário solicitar consulta em {esp_nome} para uma cidade não listada acima, oriente que a operadora oferece atendimento por telemedicina ou transborde para a fila de atendimento humano N1.")
        linhas.append("- Lembre o beneficiário idoso de anotar o dia, horário e endereço com calma.")

        with open(arquivo_saida, "w", encoding="utf-8") as f_out:
            f_out.write("\n".join(linhas) + "\n")

        print(f"  • Criado: {arquivo_saida.name} ({len(lista)} especialista(s))")

    # Arquivo geral de diretrizes e teleatendimento
    arquivo_geral = Q_DIR / "orientacoes-gerais.txt"
    linhas_geral = [
        "# Diretrizes Gerais de Atendimento - Guia Médico",
        "",
        "## Escopo da Operadora",
        "- Atendimento humanizado e focado em clareza, especialmente para o público idoso.",
        "- As consultas de pós-venda podem ser agendadas pelo bot ou consultadas diretamente pelos atendentes N1.",
        "",
        "## Casos de Especialidade Não Encontrada na Cidade",
        "- Caso a cidade do beneficiário não possua a especialidade desejada, verifique a cidade vizinha mais próxima.",
        "- Exemplo: se não houver especialista em Lauro de Freitas, consulte a disponibilidade em Salvador.",
        "- Se não houver vaga disponível ou o beneficiário preferir falar com um humano, transfira para a Fila-N1-GuiaMedico.",
        "",
        "## Contato de Emergência e Suporte",
        "- Em situações de urgência ou emergência médica, oriente o beneficiário a procurar o pronto-socorro mais próximo imediatamente ou ligar para o SAMU 192."
    ]
    with open(arquivo_geral, "w", encoding="utf-8") as f_out:
        f_out.write("\n".join(linhas_geral) + "\n")
    print(f"  • Criado: {arquivo_geral.name} (diretrizes gerais)")

    print("\n✅ Todos os arquivos derivados para o Amazon Q in Connect foram gerados com sucesso!")


if __name__ == "__main__":
    gerar_documentos_q()
