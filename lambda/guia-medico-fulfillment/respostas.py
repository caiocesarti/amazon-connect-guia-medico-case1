"""
Módulo de construção de respostas no formato Amazon Lex V2 e formatação omnichannel (Chat vs. Voz).
"""

from typing import Any


def fechar_intencao(
    intent_name: str,
    state: str,
    mensagem: str,
    session_attributes: dict[str, str] | None = None,
    slots: dict[str, Any] | None = None
) -> dict[str, Any]:
    """
    Monta resposta Lex V2 com dialogAction.type = 'Close'.
    state deve ser 'Fulfilled', 'Failed' ou 'InProgress'.
    """
    return {
        "sessionState": {
            "sessionAttributes": session_attributes or {},
            "dialogAction": {
                "type": "Close"
            },
            "intent": {
                "name": intent_name,
                "slots": slots or {},
                "state": state
            }
        },
        "messages": [
            {
                "contentType": "PlainText",
                "content": mensagem
            }
        ]
    }


def solicitar_intencao(
    mensagem: str,
    session_attributes: dict[str, str] | None = None
) -> dict[str, Any]:
    """
    Monta resposta Lex V2 com dialogAction.type = 'ElicitIntent'.
    Mantém a conversa aberta dentro do Lex V2 aguardando a próxima fala do usuário
    sem devolver o controle para o Contact Flow (evitando prompts duplicados).
    """
    return {
        "sessionState": {
            "sessionAttributes": session_attributes or {},
            "dialogAction": {
                "type": "ElicitIntent"
            }
        },
        "messages": [
            {
                "contentType": "PlainText",
                "content": mensagem
            }
        ]
    }


def solicitar_slot(
    intent_name: str,
    slot_to_elicit: str,
    mensagem: str,
    session_attributes: dict[str, str] | None = None,
    slots: dict[str, Any] | None = None
) -> dict[str, Any]:
    """Monta resposta Lex V2 com dialogAction.type = 'ElicitSlot'."""
    return {
        "sessionState": {
            "sessionAttributes": session_attributes or {},
            "dialogAction": {
                "type": "ElicitSlot",
                "slotToElicit": slot_to_elicit
            },
            "intent": {
                "name": intent_name,
                "slots": slots or {},
                "state": "InProgress"
            }
        },
        "messages": [
            {
                "contentType": "PlainText",
                "content": mensagem
            }
        ]
    }


def formatar_data_br(data_iso: str) -> str:
    """Converte data ISO 'YYYY-MM-DD' para o padrão brasileiro 'DD/MM/YYYY'."""
    texto = (data_iso or "").strip()
    partes = texto.split("-")
    if len(partes) == 3 and len(partes[0]) == 4:
        return f"{partes[2]}/{partes[1]}/{partes[0]}"
    return texto


MESES_EXTENSO = [
    "", "janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho",
    "agosto", "setembro", "outubro", "novembro", "dezembro",
]


def formatar_data_voz(data_iso: str) -> str:
    """Converte '2026-11-10' em '10 de novembro' (leitura natural pela Polly, sem 'barra')."""
    partes = (data_iso or "").strip().split("-")
    if len(partes) == 3 and len(partes[0]) == 4 and partes[1].isdigit() and 1 <= int(partes[1]) <= 12:
        return f"{int(partes[2])} de {MESES_EXTENSO[int(partes[1])]}"
    return data_iso


def nome_curto(nome: str) -> str:
    """'Dra. Mariana Rios Fictícia' -> 'Mariana Rios'"""
    return (nome or "").replace("Dra. ", "").replace("Dr. ", "").split(" Fict")[0]


def formatar_horario_voz(horario: str) -> str:
    """Converte '08:30' ou '09:00' em texto fluido para síntese de voz (Polly)."""
    partes = (horario or "").split(":")
    if len(partes) != 2:
        return horario
    hora = int(partes[0])
    minuto = int(partes[1])
    if minuto == 0:
        return f"{hora} horas"
    return f"{hora} horas e {minuto} minutos"


def formatar_resposta_busca(
    especialistas: list[dict[str, Any]],
    especialidade: str,
    cidade: str,
    canal: str = "CHAT",
    cidades_alternativas: list[str] | None = None
) -> str:
    """
    Formata a lista de até 3 especialistas encontrados (ou mensagem de ausência),
    adaptando a linguagem para Chat (lista visual) ou Voz (frases pausadas para idosos).
    """
    canal_upper = (canal or "CHAT").upper()

    if not especialistas:
        alt_txt = ""
        if cidades_alternativas:
            alt_txt = f" Temos atendimento dessa especialidade em: {', '.join(cidades_alternativas[:3])}."
        if canal_upper == "VOICE":
            return (
                f"No momento não temos especialistas de {especialidade} cadastrados em {cidade}."
                f"{alt_txt} Se preferir, diga atendente para falar com uma pessoa."
            )
        return (
            f"No momento não encontramos especialistas de {especialidade} em {cidade}.{alt_txt} "
            "Deseja buscar em outra cidade ou falar com um atendente humano?"
        )

    selecionados = especialistas[:3]

    if canal_upper == "VOICE":
        frases = [f"Encontrei {len(selecionados)} opção de {especialidade} em {cidade}."] if len(selecionados) == 1 else [
            f"Encontrei {len(selecionados)} opções de {especialidade} em {cidade}."
        ]
        for idx, esp in enumerate(selecionados, start=1):
            disp_lista = esp.get("disponibilidade", [])
            agenda_voz = []
            for d in disp_lista[:2]:
                dt = formatar_data_voz(d.get("data", ""))
                hrs = [formatar_horario_voz(h) for h in d.get("horarios", [])[:3]]
                if dt and hrs:
                    agenda_voz.append(f"dia {dt}, às {', '.join(hrs)}")
            agenda_str = "; ou ".join(agenda_voz) if agenda_voz else "sem horários livres"
            frases.append(
                f"Opção {idx}: {esp['nome']}, no endereço {esp['endereco']}, "
                f"com horários no {agenda_str}."
            )
        frases.append("Com qual médico você quer agendar? Diga o nome ou o número da opção.")
        return " ".join(frases)

    # Formato CHAT: pensado para beneficiários idosos — máximo de 3 médicos (ordenados pela vaga mais próxima),
    # destacando Bairro, Endereço e até 2 datas com os primeiros horários para não sobrecarregar a leitura.
    total_encontrados = len(especialistas)
    selecionados = especialistas[:3]
    aviso_filtro = (
        f" (exibindo os {len(selecionados)} com vagas mais próximas de {total_encontrados} na região)"
        if total_encontrados > len(selecionados)
        else ""
    )

    linhas = [f"Encontrei {len(selecionados)} opção(ões) de {especialidade} em {cidade}{aviso_filtro}:\n"]
    for idx, esp in enumerate(selecionados, start=1):
        disp_lista = esp.get("disponibilidade", [])
        agenda_chat = []
        for d in disp_lista[:2]:
            dt = formatar_data_br(d.get("data", ""))
            hrs = ", ".join(d.get("horarios", [])[:3])
            if dt and hrs:
                agenda_chat.append(f"{dt} ({hrs})")
        agenda_str = " ou ".join(agenda_chat) if agenda_chat else "Sem horários disponíveis"
        linhas.append(
            f"{idx}. {esp['nome']} ({esp.get('crm', '')})\n"
            f"   📍 Endereço: {esp['endereco']}\n"
            f"   📅 Próximas vagas: {agenda_str}\n"
        )
    primeiro_exemplo = nome_curto(selecionados[0]["nome"])
    linhas.append(
        f"Com qual médico você quer agendar? "
        f"Diga o nome (ex.: {primeiro_exemplo}) ou o número da opção."
    )
    return "\n".join(linhas)


def formatar_resposta_agendamento(resultado: dict[str, Any], canal: str = "CHAT") -> str:
    """Formata a confirmação do agendamento mock (ou mensagem de erro/sugestão)."""
    canal_upper = (canal or "CHAT").upper()

    if not resultado.get("sucesso"):
        return resultado.get("mensagem", "Não foi possível concluir o agendamento. Deseja falar com um atendente?")

    prof = resultado["profissional"]
    protocolo = resultado["protocolo"]
    data = formatar_data_br(resultado["data"])
    horario = resultado["horario"]

    if canal_upper == "VOICE":
        hora_falada = formatar_horario_voz(horario)
        protocolo_pausado = ", ".join(list(protocolo.replace("-", " ")))
        return (
            f"Pronto! Sua consulta simulada foi agendada com sucesso. "
            f"Será com {prof['nome']}, no dia {formatar_data_voz(resultado['data'])}, às {hora_falada}, "
            f"no endereço {prof['endereco']}, em {prof['cidade']}. "
            f"Anote com calma o seu protocolo: {protocolo_pausado}. "
            f"Repetindo o protocolo: {protocolo_pausado}."
        )

    return (
        f"Agendamento confirmado (simulação)!\n"
        f"• Protocolo: {protocolo}\n"
        f"• Profissional: {prof['nome']} ({prof['especialidade']} - {prof['id']})\n"
        f"• Data e Horário: {data} às {horario}\n"
        f"• Local: {prof['endereco']} — {prof['cidade']}/{prof['uf']}"
    )
