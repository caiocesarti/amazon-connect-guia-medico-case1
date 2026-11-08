"""
Módulo de agendamento mock do Guia Médico.
Valida profissional, data e horário contra o dataset simulado e gera protocolo fictício
no formato GM-AAAAMMDD-XXXX sem persistir dados pessoais.
"""

import hashlib
import re
from typing import Any

from busca import normalizar_cidade, normalizar_especialidade, normalizar_texto
from interpretacao import pontuar_nome

PROTOCOLO_REGEX = re.compile(r"^GM-\d{8}-\d{4}$")


def normalizar_data_entrada(data_str: str | None) -> str:
    """
    Aceita datas tanto no padrão brasileiro 'DD/MM/YYYY' (ou 'DD-MM-YYYY' / 'DD/MM')
    quanto no padrão ISO 'YYYY-MM-DD', retornando sempre 'YYYY-MM-DD' para busca no dataset.
    """
    texto = (data_str or "").strip()
    m_br = re.match(r"^(\d{1,2})[/-](\d{1,2})[/-](\d{4})$", texto)
    if m_br:
        dia, mes, ano = int(m_br.group(1)), int(m_br.group(2)), int(m_br.group(3))
        return f"{ano:04d}-{mes:02d}-{dia:02d}"
    m_curta = re.match(r"^(\d{1,2})[/-](\d{1,2})$", texto)
    if m_curta:
        dia, mes = int(m_curta.group(1)), int(m_curta.group(2))
        return f"2026-{mes:02d}-{dia:02d}"
    return texto


def formatar_data_br(data_iso: str | None) -> str:
    """Converte 'YYYY-MM-DD' para 'DD/MM/YYYY' para exibição ao usuário."""
    texto = normalizar_data_entrada(data_iso)
    partes = texto.split("-")
    if len(partes) == 3 and len(partes[0]) == 4:
        return f"{partes[2]}/{partes[1]}/{partes[0]}"
    return (data_iso or "").strip()


def gerar_protocolo(profissional_id: str, data: str, horario: str) -> str:
    """
    Gera um código de protocolo fictício no formato GM-AAAAMMDD-XXXX.
    Usa hash determinístico sobre os parâmetros do agendamento (sem dados pessoais).
    """
    data_limpa = re.sub(r"\D", "", data or "")
    if len(data_limpa) != 8:
        data_limpa = "20261110"

    chave = f"{normalizar_texto(profissional_id)}|{data}|{horario}".encode("utf-8")
    digest = hashlib.sha256(chave).hexdigest()
    sufixo_numerico = int(digest[:8], 16) % 9000 + 1000
    return f"GM-{data_limpa}-{sufixo_numerico:04d}"


def localizar_profissional(
    dataset: dict[str, Any],
    identificador: str | None,
    especialidade: str | None = None,
    cidade: str | None = None
) -> dict[str, Any] | None:
    """
    Localiza um especialista pelo ID (ex: 'esp-001' ou '001') ou por parte do nome
    (para facilitar quando o beneficiário idoso fala o nome do médico na voz).
    """
    if not identificador:
        return None

    termo = normalizar_texto(identificador)
    esp_alvo = normalizar_especialidade(especialidade) if especialidade else None
    cid_alvo = normalizar_cidade(cidade) if cidade else None

    # Normaliza caso o usuário diga "esp 001", apenas "001", ou caso o Lex concatene ex: "esp-0012026-11-10"
    m_esp = re.search(r"esp[- ]?(\d{1,3})", termo)
    if m_esp:
        termo_id = f"esp-{int(m_esp.group(1)):03d}"
    else:
        termo_id = termo.replace(" ", "-")
        if termo_id.isdigit():
            termo_id = f"esp-{int(termo_id):03d}"

    especialistas = dataset.get("especialistas", [])

    # 1. Busca exata por ID
    for esp in especialistas:
        if normalizar_texto(esp.get("id")) in (termo, termo_id):
            return esp

    # 2. Busca pelo nome em qualquer frase ("Mariana Rios", "Quero agendar com a doutora Mariana",
    #    "Dra Mariana Rios Fictícia", "marianarios"). Vence quem tiver mais tokens do nome citados,
    #    priorizando os médicos da especialidade/cidade da conversa.
    for tentar_sem_filtro in (False, True):
        melhor, melhor_pontos = None, 0
        for esp in especialistas:
            if not tentar_sem_filtro:
                if esp_alvo and normalizar_texto(esp.get("especialidade_norm")) != esp_alvo:
                    continue
                if cid_alvo and normalizar_texto(esp.get("cidade_norm")) != cid_alvo:
                    continue
            pontos = pontuar_nome(identificador, esp.get("nome"))
            if pontos > melhor_pontos:
                melhor, melhor_pontos = esp, pontos
        if melhor:
            return melhor
        if not (esp_alvo or cid_alvo):
            break

    return None


def listar_proximos_horarios(profissional: dict[str, Any], limite: int = 3) -> list[str]:
    """Retorna uma lista legível dos próximos horários disponíveis do profissional (em DD/MM/AAAA)."""
    sugestoes = []
    for item in profissional.get("disponibilidade", []):
        dt = formatar_data_br(item.get("data", ""))
        for hr in item.get("horarios", []):
            sugestoes.append(f"{dt} às {hr}")
            if len(sugestoes) >= limite:
                return sugestoes
    return sugestoes


def validar_e_agendar(
    dataset: dict[str, Any],
    profissional_id: str | None,
    data: str | None,
    horario: str | None,
    especialidade: str | None = None,
    cidade: str | None = None
) -> dict[str, Any]:
    """
    Valida se o profissional existe e possui a data e horário disponíveis.
    Retorna dicionário estruturado com sucesso, protocolo e metadados.
    """
    profissional = localizar_profissional(dataset, profissional_id, especialidade, cidade)
    if not profissional:
        return {
            "sucesso": False,
            "erro": "profissional_nao_encontrado",
            "mensagem": (
                f"Não encontrei o médico '{profissional_id or ''}' no Guia Médico. "
                "Por favor, informe o nome e sobrenome do profissional (por exemplo: Dra. Mariana Rios ou Dr. Carlos Eduardo)."
            )
        }

    if not profissional.get("aceita_novos_pacientes", True):
        return {
            "sucesso": False,
            "erro": "profissional_indisponivel",
            "profissional": profissional,
            "mensagem": f"{profissional['nome']} não está aceitando novos agendamentos no momento."
        }

    data_norm = normalizar_data_entrada(data)
    data_br = formatar_data_br(data_norm)
    horario_norm = (horario or "").strip()[:5]  # Garante HH:MM mesmo se vier HH:MM:SS do Lex

    disponibilidade = profissional.get("disponibilidade", [])
    bloco_data = next((d for d in disponibilidade if d.get("data") == data_norm), None)

    if not bloco_data:
        sugestoes = listar_proximos_horarios(profissional)
        return {
            "sucesso": False,
            "erro": "data_indisponivel",
            "profissional": profissional,
            "sugestoes": sugestoes,
            "mensagem": (
                f"{profissional['nome']} não possui agenda na data {data_br}. "
                f"Próximos horários disponíveis: {', '.join(sugestoes)}."
            )
        }

    horarios_dia = bloco_data.get("horarios", [])
    if horario_norm not in horarios_dia:
        sugestoes_dia = [f"{data_br} às {h}" for h in horarios_dia]
        return {
            "sucesso": False,
            "erro": "horario_indisponivel",
            "profissional": profissional,
            "sugestoes": sugestoes_dia,
            "mensagem": (
                f"O horário {horario_norm} não está disponível para {profissional['nome']} no dia {data_br}. "
                f"Horários livres nesse dia: {', '.join(horarios_dia)}."
            )
        }

    protocolo = gerar_protocolo(profissional["id"], data_norm, horario_norm)
    return {
        "sucesso": True,
        "protocolo": protocolo,
        "profissional": profissional,
        "data": data_norm,
        "horario": horario_norm
    }
