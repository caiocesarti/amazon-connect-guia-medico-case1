"""
Testes unitários e de integração local para o módulo de busca e handler Lex V2 (sem AWS).
"""

import json
import sys
from pathlib import Path

# Adiciona o diretório da Lambda ao sys.path para importação direta
LAMBDA_DIR = Path(__file__).resolve().parent.parent
if str(LAMBDA_DIR) not in sys.path:
    sys.path.insert(0, str(LAMBDA_DIR))

from busca import (  # noqa: E402
    buscar_especialistas,
    listar_cidades_com_especialidade,
    normalizar_cidade,
    normalizar_especialidade,
    normalizar_texto,
)
from handler import carregar_dataset, lambda_handler  # noqa: E402

EVENTOS_DIR = Path(__file__).resolve().parent / "eventos"


def test_normalizacao_acentos_maiusculas_e_sinonimos():
    assert normalizar_texto("  São Paulo  ") == "sao paulo"
    assert normalizar_texto("Clínica Geral") == "clinica geral"
    assert normalizar_especialidade("MÉDICO DO CORAÇÃO") == "cardiologia"
    assert normalizar_especialidade("dor no joelho") == "ortopedia"
    assert normalizar_especialidade("médico de vista") == "oftalmologia"
    assert normalizar_cidade("Sampa") == "sao paulo"
    assert normalizar_cidade("Carapicuíba") == "carapicuiba"


def test_busca_com_resultado_salvador_cardiologia():
    dataset = carregar_dataset()
    resultados = buscar_especialistas(dataset, "Cardiologia", "Salvador", limite=3)
    assert len(resultados) == 2
    ids = [r["id"] for r in resultados]
    assert "esp-001" in ids
    assert "esp-002" in ids
    # Ordenado pela data mais próxima (esp-001 tem 2026-11-10)
    assert resultados[0]["id"] == "esp-001"


def test_busca_sem_resultado_caso_de_borda():
    dataset = carregar_dataset()
    # Lauro de Freitas não possui Dermatologia no dataset simulado
    resultados = buscar_especialistas(dataset, "dermatologia", "Lauro de Freitas")
    assert resultados == []
    # Mas outras cidades possuem Dermatologia para sugerir ao beneficiário
    cidades_alt = listar_cidades_com_especialidade(dataset, "dermatologia")
    assert "Salvador" in cidades_alt
    assert "Feira de Santana" in cidades_alt


def test_busca_cidade_com_unico_profissional():
    dataset = carregar_dataset()
    resultados = buscar_especialistas(dataset, "cardiologia", "Carapicuíba")
    assert len(resultados) == 1
    assert resultados[0]["id"] == "esp-028"
    assert resultados[0]["cidade"] == "Carapicuíba"


def test_busca_respeita_limite_maximo_3():
    dataset = carregar_dataset()
    # Busca Cardiologia em todas as cidades (há 8 no dataset), mas limite padrão é 3
    resultados = buscar_especialistas(dataset, "cardiologia", cidade=None, limite=3)
    assert len(resultados) == 3


def test_handler_consultar_especialidade_evento_json():
    with open(EVENTOS_DIR / "consultar_especialidade.json", "r", encoding="utf-8") as f:
        evento = json.load(f)

    resposta = lambda_handler(evento)
    attrs = resposta["sessionState"]["sessionAttributes"]
    msg = resposta["messages"][0]["content"]

    assert resposta["sessionState"]["dialogAction"]["type"] == "ElicitSlot"
    assert resposta["sessionState"]["intent"]["name"] == "AgendarConsulta"
    assert resposta["sessionState"]["dialogAction"]["slotToElicit"] == "cidade"
    assert attrs["gm_intencao"] == "ConsultarEspecialidade"
    assert attrs["gm_especialidade"] == "cardiologia"
    assert "Salvador" in msg


def test_handler_buscar_por_localidade_voz_idoso():
    with open(EVENTOS_DIR / "buscar_por_localidade.json", "r", encoding="utf-8") as f:
        evento = json.load(f)

    resposta = lambda_handler(evento)
    attrs = resposta["sessionState"]["sessionAttributes"]
    msg = resposta["messages"][0]["content"]

    assert resposta["sessionState"]["dialogAction"]["type"] == "ElicitSlot"
    assert resposta["sessionState"]["intent"]["name"] == "AgendarConsulta"
    assert attrs["gm_canal"] == "VOICE"
    assert attrs["gm_especialidade"] == "cardiologia"
    assert attrs["gm_cidade"] == "Salvador"
    assert "Dra. Mariana Rios Fictícia" in msg
    assert "horas" in msg  # Horário falado por extenso para voz


def test_handler_atendente_humano_e_fallback_2x():
    evento_humano = {
        "inputMode": "Speech",
        "sessionState": {
            "sessionAttributes": {"gm_canal": "VOICE"},
            "intent": {"name": "AtendenteHumano", "slots": {}}
        }
    }
    resp_humano = lambda_handler(evento_humano)
    assert resp_humano["sessionState"]["sessionAttributes"]["gm_motivo_transbordo"] == "pedido_humano"

    # Fallback 1ª vez -> pede para repetir
    evento_fb1 = {
        "inputMode": "Text",
        "sessionState": {
            "sessionAttributes": {},
            "intent": {"name": "FallbackIntent", "slots": {}}
        }
    }
    resp_fb1 = lambda_handler(evento_fb1)
    attrs_fb1 = resp_fb1["sessionState"]["sessionAttributes"]
    assert attrs_fb1["gm_falhas_seguidas"] == "1"
    assert "gm_motivo_transbordo" not in attrs_fb1

    # Fallback 2ª vez seguida -> marca transbordo nao_entendido
    evento_fb2 = {
        "inputMode": "Text",
        "sessionState": {
            "sessionAttributes": attrs_fb1,
            "intent": {"name": "FallbackIntent", "slots": {}}
        }
    }
    resp_fb2 = lambda_handler(evento_fb2)
    attrs_fb2 = resp_fb2["sessionState"]["sessionAttributes"]
    assert attrs_fb2["gm_falhas_seguidas"] == "2"
    assert attrs_fb2["gm_motivo_transbordo"] == "nao_entendido"
