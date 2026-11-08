"""
Testes unitários e de integração local para o módulo de agendamento mock (sem AWS).
"""

import json
import sys
from pathlib import Path

LAMBDA_DIR = Path(__file__).resolve().parent.parent
if str(LAMBDA_DIR) not in sys.path:
    sys.path.insert(0, str(LAMBDA_DIR))

from agendamento import (  # noqa: E402
    PROTOCOLO_REGEX,
    gerar_protocolo,
    localizar_profissional,
    validar_e_agendar,
)
from handler import carregar_dataset, lambda_handler  # noqa: E402

EVENTOS_DIR = Path(__file__).resolve().parent / "eventos"


def test_formato_protocolo_ficticio():
    protocolo = gerar_protocolo("esp-001", "2026-11-10", "08:30")
    assert PROTOCOLO_REGEX.match(protocolo)
    assert protocolo.startswith("GM-20261110-")


def test_localizar_profissional_por_id_e_por_nome():
    dataset = carregar_dataset()
    por_id = localizar_profissional(dataset, "esp-001")
    assert por_id is not None
    assert por_id["nome"] == "Dra. Mariana Rios Fictícia"

    # Quando o beneficiário idoso diz apenas o número ou o nome do médico
    por_numero = localizar_profissional(dataset, "001")
    assert por_numero is not None
    assert por_numero["id"] == "esp-001"

    por_nome = localizar_profissional(dataset, "Mariana Rios", "cardiologia", "Salvador")
    assert por_nome is not None
    assert por_nome["id"] == "esp-001"


def test_agendamento_valido_sucesso():
    dataset = carregar_dataset()
    res = validar_e_agendar(
        dataset=dataset,
        profissional_id="esp-001",
        data="2026-11-10",
        horario="08:30",
        especialidade="cardiologia",
        cidade="Salvador"
    )
    assert res["sucesso"] is True
    assert PROTOCOLO_REGEX.match(res["protocolo"])
    assert res["profissional"]["id"] == "esp-001"


def test_agendamento_horario_inexistente_sugere_horarios():
    dataset = carregar_dataset()
    res = validar_e_agendar(
        dataset=dataset,
        profissional_id="esp-001",
        data="2026-11-10",
        horario="22:00"
    )
    assert res["sucesso"] is False
    assert res["erro"] == "horario_indisponivel"
    assert "08:30" in res["mensagem"]


def test_agendamento_data_indisponivel():
    dataset = carregar_dataset()
    res = validar_e_agendar(
        dataset=dataset,
        profissional_id="esp-001",
        data="2026-12-25",
        horario="08:30"
    )
    assert res["sucesso"] is False
    assert res["erro"] == "data_indisponivel"
    assert len(res["sugestoes"]) > 0


def test_agendamento_profissional_inexistente():
    dataset = carregar_dataset()
    res = validar_e_agendar(
        dataset=dataset,
        profissional_id="esp-999",
        data="2026-11-10",
        horario="08:30"
    )
    assert res["sucesso"] is False
    assert res["erro"] == "profissional_nao_encontrado"


def test_handler_agendar_consulta_evento_json():
    with open(EVENTOS_DIR / "agendar_consulta.json", "r", encoding="utf-8") as f:
        evento = json.load(f)

    resposta = lambda_handler(evento)
    intent_state = resposta["sessionState"]["intent"]["state"]
    attrs = resposta["sessionState"]["sessionAttributes"]
    msg = resposta["messages"][0]["content"]

    assert intent_state == "Fulfilled"
    assert PROTOCOLO_REGEX.match(attrs["gm_protocolo"])
    assert "GM-20261110-" in msg
    assert "Dra. Mariana Rios Fictícia" in msg
    assert "Agendado GM-20261110-" in attrs["gm_resumo"]
