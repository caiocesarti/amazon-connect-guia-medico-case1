"""
Testes de conversa ponta a ponta (multi-turno) simulando o Amazon Lex V2 no CHAT e na VOZ.

Cada turno reaproveita o sessionState devolvido pela Lambda no turno anterior, exatamente como o
Lex V2 faz em produção, inclusive simulando distorções reais dos slots nativos:
- AMAZON.AlphaNumeric transformando "Mariana Rios" em "MarianaRios"
- AMAZON.Date (padrão americano) transformando "10/11/2026" em 2026-10-11
- o Lex classificando a resposta do usuário em outra intenção (BuscarPorLocalidade/FallbackIntent)
"""

import sys
from pathlib import Path

import pytest

LAMBDA_DIR = Path(__file__).resolve().parent.parent
if str(LAMBDA_DIR) not in sys.path:
    sys.path.insert(0, str(LAMBDA_DIR))

from agendamento import PROTOCOLO_REGEX  # noqa: E402
from handler import lambda_handler  # noqa: E402

FRASES_PROIBIDAS_APOS_ESCOLHA = ("Temos estas opções", "Encontrei", "Com qual médico")


def _slot(v):
    return {"value": {"originalValue": v, "interpretedValue": v, "resolvedValues": [v]}}


def turno(resp_anterior, texto, modo="Text", intent=None, slots_lex=None):
    """Monta o próximo evento Lex V2 a partir da resposta anterior da Lambda."""
    estado = (resp_anterior or {}).get("sessionState", {})
    intent_ant = estado.get("intent") or {}
    slots = dict(intent_ant.get("slots") or {})
    slots.update(slots_lex or {})
    evento = {
        "messageVersion": "1.0",
        "invocationSource": "DialogCodeHook",
        "inputMode": modo,
        "inputTranscript": texto,
        "sessionState": {
            "sessionAttributes": dict(estado.get("sessionAttributes") or {}),
            "intent": {"name": intent or intent_ant.get("name") or "FallbackIntent", "slots": slots},
        },
    }
    if modo == "Speech":
        evento["transcriptions"] = [{"transcription": texto, "transcriptionConfidence": 0.9}]
    resp = lambda_handler(evento)
    msg = resp["messages"][0]["content"]
    assert msg.strip(), "A Lambda nunca pode devolver mensagem em branco"
    return resp, msg


def busca_inicial(modo="Text", texto="Procuro cardiologista em Salvador"):
    return turno(
        None, texto, modo=modo, intent="BuscarPorLocalidade",
        slots_lex={"especialidade": _slot("cardiologia"), "cidade": _slot("Salvador")},
    )


def _acao(resp):
    return resp["sessionState"]["dialogAction"]


# ------------------------------------------------------------------------------------------------
# CHAT
# ------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("resposta_medico,slot_alfa", [
    ("Mariana Rios", "MarianaRios"),
    ("Quero agendar com Mariana Rios", "Quero"),
    ("Dra. Mariana", None),
    ("mariana rios fictícia", None),
    ("opção 1", "1"),
    ("1", "1"),
    ("a primeira", None),
])
def test_chat_escolha_do_medico_avanca_para_data(resposta_medico, slot_alfa):
    r1, m1 = busca_inicial()
    assert _acao(r1) == {"type": "ElicitSlot", "slotToElicit": "profissional_id"}
    assert "Dra. Mariana Rios Fictícia" in m1 and "10/11/2026" in m1

    slots_lex = {"profissional_id": _slot(slot_alfa)} if slot_alfa else None
    r2, m2 = turno(r1, resposta_medico, slots_lex=slots_lex)
    assert _acao(r2)["slotToElicit"] == "data", m2
    assert "Dra. Mariana Rios Fictícia" in m2
    assert "10/11/2026" in m2 and "12/11/2026" in m2
    assert not any(f in m2 for f in FRASES_PROIBIDAS_APOS_ESCOLHA)


def test_chat_fluxo_completo_multiturno():
    r1, _ = busca_inicial()
    r2, _ = turno(r1, "Mariana Rios", slots_lex={"profissional_id": _slot("MarianaRios")})
    # AMAZON.Date americano inverte 10/11/2026 -> 2026-10-11; a Lambda deve usar o texto real
    r3, m3 = turno(r2, "10/11/2026", slots_lex={"data": _slot("2026-10-11")})
    assert _acao(r3)["slotToElicit"] == "horario", m3
    assert "08:30" in m3 and "10:00" in m3 and "14:00" in m3

    r4, m4 = turno(r3, "08:30", slots_lex={"horario": _slot("08:30")})
    assert _acao(r4)["type"] == "Close"
    assert r4["sessionState"]["intent"]["name"] == "AgendarConsulta"
    assert r4["sessionState"]["intent"]["state"] == "Fulfilled"
    attrs = r4["sessionState"]["sessionAttributes"]
    assert PROTOCOLO_REGEX.match(attrs["gm_protocolo"])
    assert attrs["gm_protocolo"].startswith("GM-20261110-")
    assert "10/11/2026 às 08:30" in m4 and "Dra. Mariana Rios Fictícia" in m4


def test_chat_lex_classifica_nome_em_outra_intencao():
    """Mesmo se o Lex mandar 'Mariana Rios' como BuscarPorLocalidade/Fallback, o contexto vence."""
    r1, _ = busca_inicial()
    for intent in ("BuscarPorLocalidade", "FallbackIntent", "ConsultarEspecialidade"):
        r2, m2 = turno(r1, "Mariana Rios", intent=intent)
        assert _acao(r2)["slotToElicit"] == "data", (intent, m2)


def test_chat_segundo_medico_e_data_curta():
    r1, _ = busca_inicial()
    r2, m2 = turno(r1, "Quero marcar com o Dr. Carlos Eduardo")
    assert "Dr. Carlos Eduardo Fictício" in m2
    r3, m3 = turno(r2, "dia 13")
    assert _acao(r3)["slotToElicit"] == "horario"
    assert "13/11/2026" in m3
    r4, m4 = turno(r3, "o primeiro horário")
    assert r4["sessionState"]["sessionAttributes"]["gm_protocolo"].startswith("GM-20261113-")
    assert "08:00" in m4


def test_chat_tudo_numa_frase_so():
    r1, _ = busca_inicial()
    r2, m2 = turno(r1, "Quero agendar com Mariana Rios dia 12/11/2026 às 11:30")
    assert _acao(r2)["type"] == "Close"
    assert "12/11/2026 às 11:30" in m2


def test_chat_data_e_horario_invalidos_nao_entram_em_loop():
    r1, _ = busca_inicial()
    r2, _ = turno(r1, "Mariana Rios")
    r3, m3 = turno(r2, "25/12/2026")
    assert "não atende no dia 25/12/2026" in m3
    assert _acao(r3)["slotToElicit"] == "data"
    r4, _ = turno(r3, "10/11/2026")
    r5, m5 = turno(r4, "22:00")
    assert "não está livre" in m5
    r6, m6 = turno(r5, "14:00")
    assert _acao(r6)["type"] == "Close" and "14:00" in m6


def test_chat_nome_nao_reconhecido_simplifica_e_depois_transfere():
    r1, _ = busca_inicial()
    r2, m2 = turno(r1, "xyz qualquer")
    assert "Responda apenas com o número" in m2
    assert "1 para Mariana Rios" in m2 and "2 para Carlos Eduardo" in m2
    r3, m3 = turno(r2, "abc")
    assert "Responda apenas com o número" in m3
    r4, m4 = turno(r3, "não sei")
    assert r4["sessionState"]["intent"]["name"] == "AtendenteHumano"
    assert r4["sessionState"]["sessionAttributes"]["gm_motivo_transbordo"] == "nao_entendido"


def test_chat_agendar_do_zero_pergunta_especialidade_cidade_medico():
    r1, m1 = turno(None, "Quero agendar uma consulta", intent="AgendarConsulta")
    assert _acao(r1)["slotToElicit"] == "especialidade", m1
    # Lex pode não resolver "cardiologista" no slot; a Lambda entende pelo texto
    r2, m2 = turno(r1, "cardiologista")
    assert _acao(r2)["slotToElicit"] == "cidade", m2
    r3, m3 = turno(r2, "salvador")
    assert _acao(r3)["slotToElicit"] == "profissional_id", m3
    assert "1. Dra. Mariana Rios Fictícia" in m3
    r4, m4 = turno(r3, "nao sei o codigo")
    assert "Responda apenas com o número" in m4
    r5, m5 = turno(r4, "2")
    assert _acao(r5)["slotToElicit"] == "data" and "Dr. Carlos Eduardo Fictício" in m5


def test_chat_pedir_atendente_no_meio_do_agendamento():
    r1, _ = busca_inicial()
    r2, m2 = turno(r1, "quero falar com um atendente")
    assert r2["sessionState"]["intent"]["name"] == "AtendenteHumano"
    assert r2["sessionState"]["sessionAttributes"]["gm_motivo_transbordo"] == "pedido_humano"


def test_chat_nova_busca_no_meio_do_agendamento():
    r1, _ = busca_inicial()
    r2, m2 = turno(r1, "Agora quero ortopedista em Salvador", intent="BuscarPorLocalidade",
                   slots_lex={"especialidade": _slot("ortopedia"), "cidade": _slot("Salvador")})
    assert "Dr. Roberto Silveira Fictício" in m2
    assert _acao(r2)["slotToElicit"] == "profissional_id"


def test_chat_troca_cidade_no_meio_do_agendamento_mantendo_intent_lex():
    """
    Testa a recuperação em tempo real quando o usuário troca de cidade no meio do agendamento
    ('Quais médicos atendem em São Paulo?'), mesmo quando o Lex mantém intent='AgendarConsulta'
    e slot='profissional_id' preenchido com a pergunta do usuário.
    """
    r1, _ = busca_inicial()
    # Lex envia 'AgendarConsulta' porque o bot estava elicitando o slot 'profissional_id'
    r2, m2 = turno(
        r1,
        "Quais médicos atendem em São Paulo?",
        intent="AgendarConsulta",
        slots_lex={"profissional_id": _slot("Quais médicos atendem em São Paulo?")}
    )
    assert "Dr. Alexandre Guimarães Fictício" in m2
    assert "Dra. Renata Vasconcelos Fictícia" in m2
    assert _acao(r2)["slotToElicit"] == "profissional_id"
    assert r2["sessionState"]["sessionAttributes"]["gm_cidade"] == "São Paulo"
    assert r2["sessionState"]["sessionAttributes"]["gm_tentativas_etapa"] == "0"

    # Seleciona o primeiro médico de São Paulo
    r3, m3 = turno(r2, "1")
    assert _acao(r3)["slotToElicit"] == "data", m3
    assert r3["sessionState"]["sessionAttributes"]["gm_profissional_id"] == "esp-016"


# ------------------------------------------------------------------------------------------------
# VOZ (Beneficiário Idoso)
# ------------------------------------------------------------------------------------------------
def test_voz_fluxo_completo_multiturno_idoso():
    r1, m1 = busca_inicial(modo="Speech", texto="Preciso de médico do coração em Salvador")
    assert r1["sessionState"]["sessionAttributes"]["gm_canal"] == "VOICE"
    assert "Opção 1: Dra. Mariana Rios Fictícia" in m1
    assert "10 de novembro" in m1 and "8 horas e 30 minutos" in m1
    assert "/" not in m1  # nada de "barra" sendo lido pela Polly

    r2, m2 = turno(r1, "quero agendar com a doutora mariana rios", modo="Speech",
                   slots_lex={"profissional_id": _slot("mariana")})
    assert _acao(r2)["slotToElicit"] == "data", m2
    assert "10 de novembro ou 12 de novembro" in m2

    r3, m3 = turno(r2, "dia dez de novembro", modo="Speech", slots_lex={"data": _slot("2026-11-10")})
    assert _acao(r3)["slotToElicit"] == "horario", m3
    assert "8 horas e 30 minutos" in m3 and "10 horas" in m3 and "14 horas" in m3

    r4, m4 = turno(r3, "oito e meia", modo="Speech", slots_lex={"horario": _slot("08:30")})
    assert _acao(r4)["type"] == "Close"
    attrs = r4["sessionState"]["sessionAttributes"]
    assert attrs["gm_protocolo"].startswith("GM-20261110-")
    assert "10 de novembro, às 8 horas e 30 minutos" in m4
    # Protocolo soletrado com pausas e repetido para o idoso anotar
    assert m4.count("G, M,") == 2


@pytest.mark.parametrize("fala_horario,esperado", [
    ("8 horas e 30 minutos", "08:30"),
    ("às oito e meia", "08:30"),
    ("dez horas", "10:00"),
    ("às 10", "10:00"),
    ("duas da tarde", "14:00"),
    ("meio-dia e meia", None),  # não reconhecido: deve pedir de novo sem quebrar
    ("14h", "14:00"),
    ("o primeiro", "08:30"),
])
def test_voz_variacoes_de_horario(fala_horario, esperado):
    r1, _ = busca_inicial(modo="Speech")
    r2, _ = turno(r1, "Mariana Rios", modo="Speech")
    r3, _ = turno(r2, "dia 10", modo="Speech")
    r4, m4 = turno(r3, fala_horario, modo="Speech")
    if esperado:
        assert _acao(r4)["type"] == "Close", m4
        assert r4["sessionState"]["sessionAttributes"]["gm_horario"] == esperado
    else:
        assert _acao(r4)["slotToElicit"] == "horario"
        assert "Desculpe, não entendi o horário" in m4


@pytest.mark.parametrize("fala_medico", ["opção dois", "a segunda", "doutor carlos", "carlos eduardo"])
def test_voz_escolha_do_segundo_medico(fala_medico):
    r1, _ = busca_inicial(modo="Speech")
    r2, m2 = turno(r1, fala_medico, modo="Speech")
    assert _acao(r2)["slotToElicit"] == "data", m2
    assert "Dr. Carlos Eduardo Fictício" in m2
    assert "11 de novembro ou 13 de novembro" in m2


def test_voz_sem_cobertura_oferece_outras_cidades():
    r1, m1 = turno(None, "dermatologista em lauro de freitas", modo="Speech", intent="BuscarPorLocalidade",
                   slots_lex={"especialidade": _slot("dermatologia"), "cidade": _slot("Lauro de Freitas")})
    assert _acao(r1)["slotToElicit"] == "cidade"
    assert "Salvador" in m1
    r2, m2 = turno(r1, "salvador", modo="Speech")
    assert "Dra. Beatriz Mendes Fictícia" in m2
