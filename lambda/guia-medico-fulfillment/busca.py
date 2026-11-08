"""
Módulo de busca de especialistas do Guia Médico.
Contém funções puras (sem dependência direta da AWS) para facilitar testes unitários.
"""

import unicodedata
from typing import Any

# Mapa de sinônimos populares para reforçar a resolução caso o Lex envie o valor bruto
SINONIMOS_ESPECIALIDADE = {
    "cardiologista": "cardiologia",
    "coracao": "cardiologia",
    "medico do coracao": "cardiologia",
    "cardio": "cardiologia",
    "ortopedista": "ortopedia",
    "ossos": "ortopedia",
    "joelho": "ortopedia",
    "dor no joelho": "ortopedia",
    "coluna": "ortopedia",
    "dermatologista": "dermatologia",
    "pele": "dermatologia",
    "medico de pele": "dermatologia",
    "dermato": "dermatologia",
    "pediatra": "pediatria",
    "crianca": "pediatria",
    "medico de crianca": "pediatria",
    "ginecologista": "ginecologia",
    "saude da mulher": "ginecologia",
    "gineco": "ginecologia",
    "oftalmologista": "oftalmologia",
    "vista": "oftalmologia",
    "medico de vista": "oftalmologia",
    "olhos": "oftalmologia",
    "oculista": "oftalmologia",
    "clinico geral": "clinica geral",
    "clinico": "clinica geral",
    "medico geral": "clinica geral",
    "check-up": "clinica geral",
    "checkup": "clinica geral",
}

SINONIMOS_CIDADE = {
    "ssa": "salvador",
    "salvador ba": "salvador",
    "capital da bahia": "salvador",
    "lauro": "lauro de freitas",
    "lauro de freitas ba": "lauro de freitas",
    "vilas do atlantico": "lauro de freitas",
    "feira": "feira de santana",
    "feira ba": "feira de santana",
    "sampa": "sao paulo",
    "sp capital": "sao paulo",
    "sao paulo capital": "sao paulo",
    "osasco sp": "osasco",
    "carapicuiba sp": "carapicuiba",
}


def normalizar_texto(texto: str | None) -> str:
    """Remove acentos, converte para minúsculas e remove espaços extras."""
    if not texto:
        return ""
    texto_limpo = texto.strip().lower()
    nfkd = unicodedata.normalize("NFKD", texto_limpo)
    sem_acento = "".join(c for c in nfkd if not unicodedata.combining(c))
    return " ".join(sem_acento.split())


def normalizar_especialidade(especialidade: str | None) -> str:
    """Normaliza a especialidade e aplica mapa de sinônimos populares."""
    norm = normalizar_texto(especialidade)
    return SINONIMOS_ESPECIALIDADE.get(norm, norm)


def normalizar_cidade(cidade: str | None) -> str:
    """Normaliza a cidade e aplica mapa de apelidos/abreviações."""
    norm = normalizar_texto(cidade)
    return SINONIMOS_CIDADE.get(norm, norm)


def _proxima_data_hora(especialista: dict[str, Any]) -> tuple[str, str]:
    """Retorna a tupla (data, horario) mais próxima para ordenação."""
    disponibilidade = especialista.get("disponibilidade", [])
    if not disponibilidade:
        return ("9999-12-31", "23:59")
    datas_ordenadas = sorted(
        disponibilidade,
        key=lambda d: (d.get("data", "9999-12-31"), d.get("horarios", ["23:59"])[0] if d.get("horarios") else "23:59")
    )
    primeira = datas_ordenadas[0]
    horarios = sorted(primeira.get("horarios", ["23:59"]))
    return (primeira.get("data", "9999-12-31"), horarios[0] if horarios else "23:59")


def buscar_especialistas(
    dataset: dict[str, Any],
    especialidade: str,
    cidade: str | None = None,
    limite: int = 3
) -> list[dict[str, Any]]:
    """
    Filtra especialistas que aceitam novos pacientes por especialidade e (opcionalmente) cidade.
    Ordena pela disponibilidade mais próxima e limita o retorno (padrão: até 3).
    """
    esp_alvo = normalizar_especialidade(especialidade)
    cid_alvo = normalizar_cidade(cidade) if cidade else None

    if not esp_alvo:
        return []

    candidatos = []
    for esp in dataset.get("especialistas", []):
        if not esp.get("aceita_novos_pacientes", True):
            continue

        esp_item = normalizar_texto(esp.get("especialidade_norm") or esp.get("especialidade"))
        cid_item = normalizar_texto(esp.get("cidade_norm") or esp.get("cidade"))

        if esp_item != esp_alvo:
            continue
        if cid_alvo and cid_item != cid_alvo:
            continue

        candidatos.append(esp)

    candidatos.sort(key=_proxima_data_hora)
    return candidatos[: max(1, limite)]


def listar_cidades_com_especialidade(dataset: dict[str, Any], especialidade: str) -> list[str]:
    """Retorna a lista ordenada de cidades que possuem a especialidade solicitada."""
    esp_alvo = normalizar_especialidade(especialidade)
    cidades = set()
    for esp in dataset.get("especialistas", []):
        if not esp.get("aceita_novos_pacientes", True):
            continue
        esp_item = normalizar_texto(esp.get("especialidade_norm") or esp.get("especialidade"))
        if esp_item == esp_alvo and esp.get("cidade"):
            cidades.add(esp["cidade"])
    return sorted(cidades)
