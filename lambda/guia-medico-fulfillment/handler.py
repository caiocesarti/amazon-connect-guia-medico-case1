"""
AWS Lambda de Fulfillment e Gerenciamento de Diálogo para o bot GuiaMedicoBot (Amazon Lex V2 - pt_BR).
Lê o dataset simulado do S3 (com cache em memória e fallback local para testes),
executa busca de especialistas e agendamento mock com memória conversacional (máquina de estados
gm_etapa: especialidade -> cidade -> medico -> data -> horario) e preenche os atributos gm_*
para o Amazon Connect. Funciona igual no Chat (Text) e na Voz (Speech).
"""

import json
import logging
import os
import re
from pathlib import Path
from typing import Any

from agendamento import (
    formatar_data_br,
    localizar_profissional,
    validar_e_agendar,
)
from busca import (
    SINONIMOS_CIDADE,
    SINONIMOS_ESPECIALIDADE,
    buscar_especialistas,
    listar_cidades_com_especialidade,
    normalizar_cidade,
    normalizar_especialidade,
    normalizar_texto,
)
from guardrails import (
    detectar_cidade_fora_rede,
    detectar_especialidade_fora_rede,
    validar_slot_contra_texto,
    verificar_emergencia,
    verificar_injecao,
    verificar_medicacao,
)
from interpretacao import (
    coletar_textos_usuario,
    escolher_por_ordem,
    resolver_data_disponivel,
    resolver_horario_disponivel,
)
from respostas import (
    fechar_intencao,
    formatar_data_voz,
    formatar_horario_voz,
    formatar_resposta_agendamento,
    formatar_resposta_busca,
    nome_curto,
    solicitar_intencao,
    solicitar_slot,
)

VERSAO_LAMBDA = "2026-11-08.1"

LOG_LEVEL = os.environ.get("LOG_LEVEL", "INFO").upper()
logger = logging.getLogger("guia_medico_fulfillment")
logger.setLevel(getattr(logging, LOG_LEVEL, logging.INFO))

# Cache em memória entre invocações quentes da Lambda
_DATASET_CACHE: dict[str, Any] | None = None

LOCAL_DATASET_PATH = Path(__file__).resolve().parent.parent.parent / "data" / "guia-medico.json"

ETAPAS_AGENDAMENTO = ("especialidade", "cidade", "medico", "data", "horario")
MAX_TENTATIVAS_ETAPA = 3


def carregar_dataset(forcar_recarga: bool = False) -> dict[str, Any]:
    """
    Carrega o dataset do S3 usando DATA_BUCKET e DATA_KEY (com cache em memória).
    Em ambiente local de testes (quando DATA_BUCKET não está definido ou usa placeholder),
    lê diretamente de data/guia-medico.json.
    """
    global _DATASET_CACHE
    if _DATASET_CACHE is not None and not forcar_recarga:
        return _DATASET_CACHE

    bucket = os.environ.get("DATA_BUCKET", "").strip()
    key = os.environ.get("DATA_KEY", "data/guia-medico.json").strip()
    region = os.environ.get("AWS_REGION")

    if bucket and not bucket.startswith("<"):
        import boto3

        s3_kwargs = {"region_name": region} if region and not region.startswith("<") else {}
        s3_client = boto3.client("s3", **s3_kwargs)
        logger.info("Carregando dataset do S3 (chave=%s)", key)
        response = s3_client.get_object(Bucket=bucket, Key=key)
        conteudo = response["Body"].read().decode("utf-8")
        _DATASET_CACHE = json.loads(conteudo)
        return _DATASET_CACHE

    if LOCAL_DATASET_PATH.exists():
        with open(LOCAL_DATASET_PATH, "r", encoding="utf-8") as f:
            _DATASET_CACHE = json.load(f)
            return _DATASET_CACHE

    raise FileNotFoundError("Dataset guia-medico.json não encontrado no S3 nem no caminho local.")


# ----------------------------------------------------------------------------------------------
# Utilitários de slots e texto
# ----------------------------------------------------------------------------------------------
def _obter_slot(slots: dict[str, Any], nome_slot: str) -> dict[str, Any] | None:
    if not slots or not isinstance(slots, dict):
        return None
    slot_obj = slots.get(nome_slot)
    if slot_obj is None:
        for k, v in slots.items():
            if k.lower() == nome_slot.lower():
                slot_obj = v
                break
    if not slot_obj or not isinstance(slot_obj, dict):
        return None
    val = slot_obj.get("value")
    return val if isinstance(val, dict) else None


def extrair_valor_slot(slots: dict[str, Any], nome_slot: str) -> str | None:
    """Extrai o valor resolvido (ou interpretado) de um slot no formato Lex V2 (case-insensitive)."""
    val = _obter_slot(slots, nome_slot)
    if not val:
        return None
    resolved = val.get("resolvedValues")
    if isinstance(resolved, list) and len(resolved) > 0 and resolved[0]:
        return str(resolved[0])
    interpreted = val.get("interpretedValue")
    return str(interpreted) if interpreted else None


def extrair_original_slot(slots: dict[str, Any], nome_slot: str) -> str | None:
    """Extrai o originalValue bruto digitado/falado pelo usuário em um slot do Lex V2."""
    val = _obter_slot(slots, nome_slot)
    if not val:
        return None
    orig = val.get("originalValue")
    return str(orig) if orig else None


def detectar_canal(event: dict[str, Any], session_attrs: dict[str, str]) -> str:
    """Identifica se o atendimento é VOICE ou CHAT a partir do inputMode (ou atributo já salvo)."""
    input_mode = event.get("inputMode")
    if input_mode == "Speech":
        return "VOICE"
    if session_attrs.get("gm_canal"):
        return session_attrs["gm_canal"].upper()
    return "CHAT"


def _contem_termo(texto_norm: str, termo: str) -> bool:
    return bool(re.search(r"\b" + re.escape(termo) + r"\b", texto_norm))


def detectar_especialidade_texto(texto: str | None, dataset: dict[str, Any]) -> str | None:
    """Reconhece especialidade em frase livre ('médico do coração', 'cardiologista', 'pediatria')."""
    txt = normalizar_texto(texto)
    if not txt:
        return None
    candidatos = set(SINONIMOS_ESPECIALIDADE) | {
        normalizar_texto(e.get("especialidade_norm")) for e in dataset.get("especialistas", [])
    }
    for termo in sorted(candidatos, key=len, reverse=True):
        if termo and _contem_termo(txt, termo):
            return normalizar_especialidade(termo)
    return None


def detectar_cidade_texto(texto: str | None, dataset: dict[str, Any]) -> str | None:
    """Reconhece cidade em frase livre e devolve o nome oficial do dataset (ex.: 'Salvador')."""
    txt = normalizar_texto(texto)
    if not txt:
        return None
    oficiais = {normalizar_texto(e.get("cidade_norm") or e.get("cidade")): e["cidade"]
                for e in dataset.get("especialistas", []) if e.get("cidade")}
    candidatos = set(oficiais) | set(SINONIMOS_CIDADE)
    for termo in sorted(candidatos, key=len, reverse=True):
        if termo and _contem_termo(txt, termo):
            return oficiais.get(normalizar_cidade(termo))
    return None


def quer_atendente(texto: str | None) -> bool:
    return bool(re.search(r"\b(atendente|humano|pessoa de verdade|falar com alguem)\b", normalizar_texto(texto)))


def montar_slots_agendamento(
    especialidade: str | None = None,
    cidade: str | None = None,
    profissional_id: str | None = None,
    data: str | None = None,
    horario: str | None = None
) -> dict[str, Any]:
    """Monta dicionário de slots padronizado para o Lex V2."""
    def _slot(v: str | None) -> dict[str, Any] | None:
        if not v:
            return None
        return {"value": {"originalValue": v, "interpretedValue": v, "resolvedValues": [v]}}

    return {
        "especialidade": _slot(especialidade),
        "cidade": _slot(cidade),
        "profissional_id": _slot(profissional_id),
        "data": _slot(data),
        "horario": _slot(horario),
    }


def transferir_para_humano(session_attrs: dict[str, str], motivo: str, mensagem: str) -> dict[str, Any]:
    """Encerra no Lex com a intenção AtendenteHumano para o Connect seguir o ramo de transbordo."""
    session_attrs["gm_motivo_transbordo"] = motivo
    session_attrs.pop("gm_etapa", None)
    session_attrs["gm_fluxo_ativo"] = "transbordo"
    if not session_attrs.get("gm_resumo"):
        session_attrs["gm_resumo"] = f"Transbordo solicitado ({motivo})."
    return fechar_intencao(
        intent_name="AtendenteHumano",
        state="Fulfilled",
        mensagem=mensagem,
        session_attributes=session_attrs,
        slots={}
    )


def _registrar_tentativa(session_attrs: dict[str, str], etapa: str) -> int:
    """Conta quantas vezes seguidas a mesma etapa ficou sem resposta válida (anti-loop)."""
    if session_attrs.get("gm_etapa") == etapa:
        tentativas = int(session_attrs.get("gm_tentativas_etapa", "0")) + 1
    else:
        tentativas = 0
    session_attrs["gm_etapa"] = etapa
    session_attrs["gm_tentativas_etapa"] = str(tentativas)
    return tentativas


# ----------------------------------------------------------------------------------------------
# Fluxo de agendamento (máquina de estados)
# ----------------------------------------------------------------------------------------------
def conduzir_fluxo_agendamento(
    dataset: dict[str, Any],
    slots: dict[str, Any],
    session_attrs: dict[str, str],
    textos: list[str],
    canal: str
) -> dict[str, Any]:
    """
    Conduz o agendamento passo a passo usando a memória da sessão (sessionAttributes).
    Interpreta o texto REAL do usuário (inputTranscript) antes dos slots do Lex, porque o
    AMAZON.AlphaNumeric distorce nomes ("Mariana Rios") e o AMAZON.Date pode inverter dia/mês.
    Nunca repete a mesma pergunta indefinidamente: após falhas, simplifica e depois transfere.
    """
    voz = canal == "VOICE"
    etapa = session_attrs.get("gm_etapa", "")
    session_attrs["gm_fluxo_ativo"] = "agendamento"
    texto_turno = " ".join(textos)

    # --- Especialidade e cidade (texto livre -> slot validado do Lex -> sessão) ---
    slot_esp = extrair_valor_slot(slots, "especialidade")
    slot_cid = extrair_valor_slot(slots, "cidade")
    if slot_esp and not validar_slot_contra_texto(slot_esp, texto_turno, "especialidade", SINONIMOS_ESPECIALIDADE):
        slot_esp = None
    if slot_cid and not validar_slot_contra_texto(slot_cid, texto_turno, "cidade", SINONIMOS_CIDADE):
        slot_cid = None

    especialidade = (
        detectar_especialidade_texto(texto_turno, dataset)
        or slot_esp
        or session_attrs.get("gm_especialidade")
    )
    cidade_bruta = (
        detectar_cidade_texto(texto_turno, dataset)
        or slot_cid
        or session_attrs.get("gm_cidade")
    )
    if especialidade:
        especialidade = normalizar_especialidade(especialidade)
        session_attrs["gm_especialidade"] = especialidade
    cidade = None
    if cidade_bruta:
        cidade = detectar_cidade_texto(cidade_bruta, dataset) or cidade_bruta
        session_attrs["gm_cidade"] = cidade

    # --- Médico ---
    prof_obj = None
    if session_attrs.get("gm_profissional_id") and etapa != "medico":
        prof_obj = localizar_profissional(dataset, session_attrs["gm_profissional_id"])
    if not prof_obj:
        opcoes_ids = [x for x in session_attrs.get("gm_opcoes_recentes", "").split(",") if x]
        for texto in textos:
            pid = escolher_por_ordem(texto, opcoes_ids, aceitar_numero_solto=(etapa == "medico"))
            if pid:
                prof_obj = localizar_profissional(dataset, pid)
                break
            if re.fullmatch(r"[\d\s/:.-]+", texto):
                continue  # só números/datas/horas: não é nome de médico
            prof_obj = localizar_profissional(dataset, texto, especialidade, cidade)
            if prof_obj:
                break
    if not prof_obj:
        for cand in (extrair_original_slot(slots, "profissional_id"), extrair_valor_slot(slots, "profissional_id")):
            if cand and not re.fullmatch(r"[\d\s/:.-]+", cand):
                prof_obj = localizar_profissional(dataset, cand, especialidade, cidade)
                if prof_obj:
                    break

    if prof_obj:
        if session_attrs.get("gm_profissional_id") != prof_obj["id"]:
            session_attrs.pop("gm_data", None)
            session_attrs.pop("gm_horario", None)
        session_attrs["gm_profissional_id"] = prof_obj["id"]
        especialidade = prof_obj["especialidade_norm"]
        cidade = prof_obj["cidade"]
        session_attrs["gm_especialidade"] = especialidade
        session_attrs["gm_cidade"] = cidade

    # --- Data ---
    data_consulta = None
    data_fora_agenda = None
    if prof_obj:
        datas_disp = [d["data"] for d in prof_obj.get("disponibilidade", []) if d.get("data")]
        for texto in textos:
            data_consulta = resolver_data_disponivel(texto, datas_disp, etapa_data=(etapa == "data"))
            if data_consulta:
                break
        if not data_consulta:
            for cand in (extrair_valor_slot(slots, "data"), extrair_original_slot(slots, "data")):
                data_consulta = resolver_data_disponivel(cand, datas_disp, etapa_data=False)
                if data_consulta:
                    break
        if not data_consulta:
            data_consulta = session_attrs.get("gm_data")
        if data_consulta and data_consulta not in datas_disp:
            data_fora_agenda = data_consulta
            data_consulta = None
        if data_consulta and data_consulta != session_attrs.get("gm_data"):
            session_attrs.pop("gm_horario", None)
        if data_consulta:
            session_attrs["gm_data"] = data_consulta
        else:
            session_attrs.pop("gm_data", None)

    # --- Horário ---
    horario_consulta = None
    horarios_dia: list[str] = []
    if prof_obj and data_consulta:
        bloco = next((d for d in prof_obj.get("disponibilidade", []) if d.get("data") == data_consulta), {})
        horarios_dia = bloco.get("horarios", [])
        for texto in textos:
            horario_consulta = resolver_horario_disponivel(texto, horarios_dia, etapa_horario=(etapa == "horario"))
            if horario_consulta:
                break
        if not horario_consulta:
            cand = extrair_valor_slot(slots, "horario")
            if cand and cand[:5] in horarios_dia:
                horario_consulta = cand[:5]
        if not horario_consulta:
            horario_consulta = session_attrs.get("gm_horario")

    slots_atuais = montar_slots_agendamento(
        especialidade=especialidade,
        cidade=cidade,
        profissional_id=prof_obj["id"] if prof_obj else None,
        data=data_consulta,
        horario=horario_consulta,
    )

    def perguntar(slot: str, etapa_nova: str, mensagem: str) -> dict[str, Any]:
        return solicitar_slot(
            intent_name="AgendarConsulta",
            slot_to_elicit=slot,
            mensagem=mensagem,
            session_attributes=session_attrs,
            slots=slots_atuais,
        )

    # Passo 1: especialidade
    if not especialidade:
        tent = _registrar_tentativa(session_attrs, "especialidade")
        if tent >= MAX_TENTATIVAS_ETAPA:
            return transferir_para_humano(session_attrs, "nao_entendido",
                                          "Vou transferir você para um atendente que vai te ajudar a escolher a especialidade.")
        return perguntar("especialidade", "especialidade",
                         "Qual especialidade médica você procura? Por exemplo: cardiologia, ortopedia ou clínica geral.")

    # Passo 2: cidade
    if not cidade:
        tent = _registrar_tentativa(session_attrs, "cidade")
        if tent >= MAX_TENTATIVAS_ETAPA:
            return transferir_para_humano(session_attrs, "nao_entendido",
                                          "Vou transferir você para um atendente que vai te ajudar a encontrar a cidade.")
        cidades_disp = listar_cidades_com_especialidade(dataset, especialidade)
        return perguntar("cidade", "cidade",
                         f"Em qual cidade você quer ser atendido em {especialidade}? "
                         f"Temos atendimento em: {', '.join(cidades_disp)}.")

    # Passo 3: médico
    if not prof_obj:
        medicos_loc = buscar_especialistas(dataset, especialidade, normalizar_cidade(cidade), limite=3)
        if not medicos_loc:
            cidades_alt = listar_cidades_com_especialidade(dataset, especialidade)
            session_attrs.pop("gm_cidade", None)
            session_attrs["gm_etapa"] = "cidade"
            slots_atuais["cidade"] = None
            return perguntar("cidade", "cidade",
                             f"Não temos {especialidade} em {cidade}. "
                             f"Temos atendimento em: {', '.join(cidades_alt)}. Qual dessas cidades você prefere? "
                             "Ou diga atendente para falar com uma pessoa.")
        session_attrs["gm_opcoes_recentes"] = ",".join(m["id"] for m in medicos_loc)
        tent = _registrar_tentativa(session_attrs, "medico")
        if tent >= MAX_TENTATIVAS_ETAPA:
            return transferir_para_humano(session_attrs, "nao_entendido",
                                          "Não consegui identificar o médico. Vou transferir você para um atendente.")
        if tent == 0:
            linhas = [f"{i}. {m['nome']}" for i, m in enumerate(medicos_loc, start=1)]
            if voz:
                opcoes = "; ".join(f"opção {i}, {m['nome']}" for i, m in enumerate(medicos_loc, start=1))
                msg = f"Temos {len(medicos_loc)} opções de {especialidade} em {cidade}: {opcoes}. Com qual médico você quer agendar?"
            else:
                msg = (f"Temos estas opções de {especialidade} em {cidade}:\n" + "\n".join(linhas)
                       + f"\nCom qual médico você quer agendar? Diga o nome (ex.: {nome_curto(medicos_loc[0]['nome'])}) ou o número da opção.")
        else:
            opcoes = ", ".join(f"{i} para {nome_curto(m['nome'])}" for i, m in enumerate(medicos_loc, start=1))
            msg = f"Desculpe, não identifiquei o médico. Responda apenas com o número: {opcoes}."
        return perguntar("profissional_id", "medico", msg)

    # Passo 4: data
    if not data_consulta:
        datas_disp = [d["data"] for d in prof_obj.get("disponibilidade", []) if d.get("data")]
        fmt = formatar_data_voz if voz else formatar_data_br
        lista = " ou ".join(fmt(d) for d in datas_disp)
        tent = _registrar_tentativa(session_attrs, "data")
        if tent >= MAX_TENTATIVAS_ETAPA:
            return transferir_para_humano(session_attrs, "nao_entendido",
                                          "Não consegui entender a data. Vou transferir você para um atendente.")
        if data_fora_agenda:
            msg = (f"{prof_obj['nome']} não atende no dia {fmt(data_fora_agenda)}. "
                   f"As datas disponíveis são: {lista}. Qual você prefere?")
        elif tent == 0:
            msg = f"Ótimo! Vamos agendar com {prof_obj['nome']}. Qual dia você prefere: {lista}?"
        else:
            msg = f"Desculpe, não entendi a data. Diga apenas o dia: {lista}."
        return perguntar("data", "data", msg)

    # Passo 5: horário
    if not horario_consulta or horario_consulta not in horarios_dia:
        fmt_h = formatar_horario_voz if voz else (lambda h: h)
        lista_h = ", ".join(fmt_h(h) for h in horarios_dia)
        dia_txt = formatar_data_voz(data_consulta) if voz else formatar_data_br(data_consulta)
        tent = _registrar_tentativa(session_attrs, "horario")
        if tent >= MAX_TENTATIVAS_ETAPA:
            return transferir_para_humano(session_attrs, "nao_entendido",
                                          "Não consegui entender o horário. Vou transferir você para um atendente.")
        if horario_consulta:
            msg = f"O horário {fmt_h(horario_consulta)} não está livre no dia {dia_txt}. Horários livres: {lista_h}. Qual você prefere?"
        elif tent == 0:
            msg = f"No dia {dia_txt}, os horários livres são: {lista_h}. Qual horário você prefere?"
        else:
            msg = f"Desculpe, não entendi o horário. Diga um destes: {lista_h}."
        session_attrs.pop("gm_horario", None)
        slots_atuais["horario"] = None
        return perguntar("horario", "horario", msg)

    # Passo 6: tudo preenchido -> agenda (mock) e encerra
    resultado = validar_e_agendar(
        dataset=dataset,
        profissional_id=prof_obj["id"],
        data=data_consulta,
        horario=horario_consulta,
    )
    msg = formatar_resposta_agendamento(resultado, canal=canal)
    if not resultado.get("sucesso"):
        session_attrs.pop("gm_horario", None)
        slots_atuais["horario"] = None
        session_attrs["gm_etapa"] = "horario"
        return perguntar("horario", "horario", msg)

    protocolo = resultado["protocolo"]
    session_attrs["gm_horario"] = horario_consulta
    session_attrs["gm_protocolo"] = protocolo
    session_attrs["gm_fluxo_ativo"] = "concluido"
    for k in ("gm_etapa", "gm_tentativas_etapa", "gm_opcoes_recentes"):
        session_attrs.pop(k, None)
    session_attrs["gm_resumo"] = (
        f"Agendado {protocolo}: {prof_obj['nome']} ({prof_obj['especialidade']}) "
        f"em {prof_obj['cidade']} para {formatar_data_br(resultado['data'])} às {resultado['horario']}"
    )
    return fechar_intencao(
        intent_name="AgendarConsulta",
        state="Fulfilled",
        mensagem=msg,
        session_attributes=session_attrs,
        slots=slots_atuais
    )


PADRAO_TERMOS_NOVA_BUSCA = re.compile(
    r"\b(quais|qual|listar|ver|outr[oa]s?|procurar|pesquisar|buscar|tem|atende|atendem|consultar|"
    r"m[eé]dic[oa]s?|doutor[a]?s?|especialistas?|trocar|mudar|outra cidade|outro m[eé]dico|recome[cç]ar|reiniciar)\b",
    re.IGNORECASE,
)


def _eh_nova_busca(
    intent_name: str,
    slots: dict[str, Any],
    session_attrs: dict[str, str],
    texto: str,
    dataset: dict[str, Any],
) -> bool:
    """
    Detecta se o usuário está solicitando uma nova busca, trocando cidade/especialidade,
    ou querendo ver médicos/especialistas de outro local, mesmo no meio do fluxo de agendamento.
    """
    etapa = session_attrs.get("gm_etapa")
    esp_sessao = session_attrs.get("gm_especialidade")
    cid_sessao = session_attrs.get("gm_cidade")

    # Se estiver escolhendo médico e o usuário escolheu um dos médicos da lista atual, NÃO é nova busca
    if etapa == "medico":
        opcoes = [x for x in session_attrs.get("gm_opcoes_recentes", "").split(",") if x]
        if escolher_por_ordem(texto, opcoes, aceitar_numero_solto=True):
            return False
        if localizar_profissional(dataset, texto, esp_sessao, cid_sessao):
            return False

    # Se estiver escolhendo data e o usuário informou uma data válida da agenda do médico, NÃO é nova busca
    if etapa == "data":
        prof_obj = localizar_profissional(dataset, session_attrs.get("gm_profissional_id"))
        if prof_obj:
            datas = [d["data"] for d in prof_obj.get("disponibilidade", []) if d.get("data")]
            if resolver_data_disponivel(texto, datas, etapa_data=True):
                return False

    # Se estiver escolhendo horário e o usuário informou horário válido, NÃO é nova busca
    if etapa == "horario":
        prof_obj = localizar_profissional(dataset, session_attrs.get("gm_profissional_id"))
        data_sel = session_attrs.get("gm_data")
        if prof_obj and data_sel:
            bloco = next((d for d in prof_obj.get("disponibilidade", []) if d.get("data") == data_sel), {})
            if resolver_horario_disponivel(texto, bloco.get("horarios", []), etapa_horario=True):
                return False

    if intent_name in ("ConsultarEspecialidade", "BuscarPorLocalidade"):
        return True

    nova_esp = extrair_valor_slot(slots, "especialidade") or detectar_especialidade_texto(texto, dataset)
    nova_cid = (
        extrair_valor_slot(slots, "cidade")
        or detectar_cidade_texto(texto, dataset)
        or detectar_cidade_fora_rede(texto)
    )

    # 1. Troca de especialidade (se já tínhamos especialidade definida)
    if nova_esp and esp_sessao and normalizar_especialidade(nova_esp) != normalizar_especialidade(esp_sessao):
        return True

    # 2. Troca de cidade (se já tínhamos cidade definida e etapa não é de perguntar cidade)
    if nova_cid and cid_sessao and etapa != "cidade":
        if normalizar_cidade(nova_cid) != normalizar_cidade(cid_sessao):
            return True

    # 3. Termos explícitos de busca ou mudança de contexto
    if PADRAO_TERMOS_NOVA_BUSCA.search(texto or ""):
        if nova_cid or nova_esp:
            return True
        if re.search(
            r"\b(outra cidade|trocar|mudar|recome[cç]ar|reiniciar|outr[oa]s? m[eé]dic[oa]s?)\b",
            texto or "",
            re.IGNORECASE,
        ):
            return True

    return False


# ----------------------------------------------------------------------------------------------
# Ponto de entrada
# ----------------------------------------------------------------------------------------------
def lambda_handler(event: dict[str, Any], context: Any = None) -> dict[str, Any]:
    """Ponto de entrada principal para eventos do Amazon Lex V2 (DialogCodeHook e FulfillmentCodeHook)."""
    session_state = event.get("sessionState", {})
    session_attrs: dict[str, str] = dict(session_state.get("sessionAttributes") or {})
    intent = session_state.get("intent", {})
    intent_name = intent.get("name", "FallbackIntent")
    slots = intent.get("slots") or {}
    textos = coletar_textos_usuario(event)
    texto = textos[0] if textos else ""

    canal = detectar_canal(event, session_attrs)
    session_attrs["gm_canal"] = canal
    session_attrs["gm_intencao"] = intent_name
    session_attrs["gm_versao_lambda"] = VERSAO_LAMBDA

    # Log de diagnóstico sem dados pessoais (dados 100% simulados)
    logger.info(json.dumps({
        "versao": VERSAO_LAMBDA, "intent": intent_name, "fonte": event.get("invocationSource"),
        "modo": event.get("inputMode"), "texto": texto[:120], "etapa": session_attrs.get("gm_etapa"),
        "slots": {k: extrair_original_slot(slots, k) for k in slots},
    }, ensure_ascii=False))

    # Proteção FinOps contra loops/abuso de sessão (padrão: 30 interações por sessão)
    max_turnos = int(os.environ.get("MAX_SESSION_TURNS", "30"))
    turnos_atuais = int(session_attrs.get("gm_turnos_sessao", "0")) + 1
    session_attrs["gm_turnos_sessao"] = str(turnos_atuais)
    if turnos_atuais > max_turnos:
        session_attrs["gm_motivo_transbordo"] = "limite_seguranca_sessao"
        return fechar_intencao(
            intent_name=intent_name,
            state="Fulfilled",
            mensagem=(
                "Você atingiu o limite de 30 mensagens de demonstração desta sessão para proteção de custos AWS. "
                "Caso precise continuar, recarregue a página ou fale com nossa equipe."
            ),
            session_attributes=session_attrs,
            slots=slots
        )

    try:
        dataset = carregar_dataset()

        # Guardrail 1: Emergência Médica / Risco de Vida (SAMU 192)
        alerta_emergencia = verificar_emergencia(texto, canal=canal)
        if alerta_emergencia:
            session_attrs["gm_resumo"] = "Emergência médica relatada pelo beneficiário; orientado SAMU 192 e transferido para N1."
            session_attrs["gm_motivo_transbordo"] = "emergencia_medica"
            return transferir_para_humano(session_attrs, "emergencia_medica", alerta_emergencia)

        # Guardrail 2: Tentativa de Injeção de Prompt / Violação de Instruções
        alerta_injecao = verificar_injecao(texto)
        if alerta_injecao:
            session_attrs["gm_falhas_seguidas"] = "0"
            return solicitar_intencao(mensagem=alerta_injecao, session_attributes=session_attrs)

        # Guardrail 3: Prescrição / Pedido de Remédios (Automedicação)
        alerta_medicacao = verificar_medicacao(texto)
        if alerta_medicacao:
            session_attrs["gm_falhas_seguidas"] = "0"
            return solicitar_intencao(mensagem=alerta_medicacao, session_attributes=session_attrs)

        # Guardrail 4: Especialidade fora da rede credenciada simulada
        esp_fora = detectar_especialidade_fora_rede(texto)
        esp_dentro = detectar_especialidade_texto(texto, dataset)
        if esp_fora and not esp_dentro and session_attrs.get("gm_etapa") not in ("medico", "data", "horario"):
            session_attrs["gm_resumo"] = f"Especialidade fora da rede credenciada: {esp_fora}"
            msg_fora = (
                f"No momento não temos a especialidade {esp_fora} credenciada na nossa rede simulada. "
                "Nossas especialidades disponíveis são: cardiologia, ortopedia, dermatologia, ginecologia, "
                "pediatria, oftalmologia e clínica geral. Deseja consultar uma dessas ou falar com um atendente?"
            )
            return solicitar_intencao(mensagem=msg_fora, session_attributes=session_attrs)

        # Guardrail 5: Cidade fora da cobertura simulada
        cid_fora = detectar_cidade_fora_rede(texto)
        cid_dentro = detectar_cidade_texto(texto, dataset)
        if cid_fora and not cid_dentro and (
            session_attrs.get("gm_etapa") not in ("medico", "data", "horario")
            or _eh_nova_busca(intent_name, slots, session_attrs, texto, dataset)
        ):
            session_attrs["gm_resumo"] = f"Cidade fora da cobertura: {cid_fora}"
            msg_cid_fora = (
                f"Nossa rede simulada atende apenas nas regiões de São Paulo (São Paulo, Osasco, Carapicuíba) "
                f"e Salvador (Salvador, Lauro de Freitas, Feira de Santana). Não temos cobertura em {cid_fora}. "
                "Deseja buscar em uma de nossas cidades ou falar com um atendente?"
            )
            return solicitar_intencao(mensagem=msg_cid_fora, session_attributes=session_attrs)

        # 0. Pedido de atendente em qualquer ponto da conversa
        if intent_name == "AtendenteHumano" or (texto and quer_atendente(texto)):
            if not session_attrs.get("gm_resumo"):
                session_attrs["gm_resumo"] = "Beneficiário solicitou falar diretamente com atendente humano."
            return transferir_para_humano(
                session_attrs, "pedido_humano",
                "Claro! Vou transferir você agora para um de nossos atendentes. "
                "As informações que você já me passou serão encaminhadas para você não precisar repetir."
            )

        # 1. Agendamento em andamento (ou pedido de agendamento): o contexto da sessão manda,
        #    a menos que o usuário esteja realizando uma nova busca / trocando de cidade ou especialidade.
        em_agendamento = session_attrs.get("gm_fluxo_ativo") == "agendamento"
        nova_busca = _eh_nova_busca(intent_name, slots, session_attrs, texto, dataset)
        if (intent_name == "AgendarConsulta" or em_agendamento) and not nova_busca:
            session_attrs["gm_falhas_seguidas"] = "0"
            return conduzir_fluxo_agendamento(dataset, slots, session_attrs, textos, canal)

        # 2. ConsultarEspecialidade / BuscarPorLocalidade ou Nova Busca detectada no fluxo
        if intent_name in ("ConsultarEspecialidade", "BuscarPorLocalidade") or nova_busca:
            session_attrs["gm_falhas_seguidas"] = "0"
            slot_esp_lex = extrair_valor_slot(slots, "especialidade")
            slot_cid_lex = extrair_valor_slot(slots, "cidade")

            if slot_esp_lex and not validar_slot_contra_texto(slot_esp_lex, texto, "especialidade", SINONIMOS_ESPECIALIDADE):
                slot_esp_lex = None
            if slot_cid_lex and not validar_slot_contra_texto(slot_cid_lex, texto, "cidade", SINONIMOS_CIDADE):
                slot_cid_lex = None

            nova_esp_detectada = detectar_especialidade_texto(texto, dataset)
            nova_cid_detectada = detectar_cidade_texto(texto, dataset)
            quer_trocar_cidade = bool(
                re.search(
                    r"\b(outra cidade|trocar de cidade|mudar de cidade|trocar cidade|mudar cidade)\b",
                    texto or "",
                    re.IGNORECASE,
                )
            )

            especialidade = (
                nova_esp_detectada
                or slot_esp_lex
                or (session_attrs.get("gm_especialidade") if (intent_name == "BuscarPorLocalidade" or nova_busca) else None)
            )
            cidade_bruta = (
                nova_cid_detectada
                or slot_cid_lex
                or (
                    None
                    if quer_trocar_cidade
                    else session_attrs.get("gm_cidade")
                    if (intent_name == "BuscarPorLocalidade" or (nova_busca and not nova_cid_detectada))
                    else None
                )
            )

            # Limpa dados de agendamento anterior para não prender a conversa no médico antigo
            for k in (
                "gm_profissional_id",
                "gm_data",
                "gm_horario",
                "gm_protocolo",
                "gm_opcoes_recentes",
                "gm_tentativas_etapa",
            ):
                session_attrs.pop(k, None)

            if not especialidade:
                session_attrs["gm_etapa"] = "especialidade"
                session_attrs["gm_fluxo_ativo"] = "agendamento"
                return solicitar_slot(
                    intent_name="AgendarConsulta",
                    slot_to_elicit="especialidade",
                    mensagem="Qual especialidade médica você procura? Por exemplo: cardiologia, ortopedia ou clínica geral.",
                    session_attributes=session_attrs,
                    slots=montar_slots_agendamento(cidade=cidade_bruta),
                )

            esp_norm = normalizar_especialidade(especialidade)
            cidades_disp = listar_cidades_com_especialidade(dataset, esp_norm)
            session_attrs["gm_especialidade"] = esp_norm
            for k in ("gm_profissional_id", "gm_data", "gm_horario", "gm_protocolo", "gm_opcoes_recentes", "gm_tentativas_etapa"):
                session_attrs.pop(k, None)

            if not cidades_disp:
                session_attrs["gm_resumo"] = f"Especialidade sem cobertura: {esp_norm}"
                return transferir_para_humano(
                    session_attrs, "especialidade_indisponivel",
                    f"No momento não temos {esp_norm} na rede simulada. Vou transferir você para um atendente ajudar."
                )

            if not cidade_bruta:
                session_attrs["gm_fluxo_ativo"] = "agendamento"
                session_attrs["gm_etapa"] = "cidade"
                session_attrs["gm_resumo"] = f"Consulta de especialidade: {esp_norm}"
                if canal == "VOICE":
                    msg = f"Certo, temos {esp_norm}. Em qual cidade você quer ser atendido? Por exemplo, {cidades_disp[0]}."
                else:
                    msg = (f"Temos atendimento de {esp_norm} em: {', '.join(cidades_disp)}. "
                           "Em qual cidade você quer ser atendido?")
                return solicitar_slot(
                    intent_name="AgendarConsulta",
                    slot_to_elicit="cidade",
                    mensagem=msg,
                    session_attributes=session_attrs,
                    slots=montar_slots_agendamento(especialidade=esp_norm),
                )

            cidade = detectar_cidade_texto(cidade_bruta, dataset) or cidade_bruta
            session_attrs["gm_cidade"] = cidade
            encontrados = buscar_especialistas(dataset, esp_norm, normalizar_cidade(cidade), limite=3)

            if not encontrados:
                session_attrs["gm_resumo"] = f"Busca {esp_norm} em {cidade}: sem cobertura local"
                session_attrs["gm_fluxo_ativo"] = "agendamento"
                session_attrs["gm_etapa"] = "cidade"
                session_attrs.pop("gm_cidade", None)
                msg = formatar_resposta_busca([], esp_norm, cidade, canal, cidades_disp)
                return solicitar_slot(
                    intent_name="AgendarConsulta",
                    slot_to_elicit="cidade",
                    mensagem=msg,
                    session_attributes=session_attrs,
                    slots=montar_slots_agendamento(especialidade=esp_norm),
                )

            session_attrs["gm_opcoes_recentes"] = ",".join(e["id"] for e in encontrados)
            session_attrs["gm_fluxo_ativo"] = "agendamento"
            session_attrs["gm_etapa"] = "medico"
            session_attrs["gm_tentativas_etapa"] = "0"
            session_attrs["gm_resumo"] = (
                f"Busca {esp_norm} em {cidade}: {len(encontrados)} encontrado(s) "
                f"({', '.join(e['id'] for e in encontrados)})"
            )
            msg = formatar_resposta_busca(encontrados, esp_norm, cidade, canal)
            return solicitar_slot(
                intent_name="AgendarConsulta",
                slot_to_elicit="profissional_id",
                mensagem=msg,
                session_attributes=session_attrs,
                slots=montar_slots_agendamento(especialidade=esp_norm, cidade=cidade),
            )

        # 3. FallbackIntent ou intenção não mapeada
        falhas = int(session_attrs.get("gm_falhas_seguidas", "0")) + 1
        session_attrs["gm_falhas_seguidas"] = str(falhas)
        if falhas >= 2:
            session_attrs["gm_motivo_transbordo"] = "nao_entendido"
            return fechar_intencao(
                intent_name="FallbackIntent",
                state="Fulfilled",
                mensagem=(
                    "Para te atender melhor, vou transferir seu atendimento para uma pessoa da nossa equipe. "
                    "Por favor, aguarde um instante."
                ),
                session_attributes=session_attrs,
                slots={}
            )
        return solicitar_intencao(
            mensagem=(
                "Desculpe, não entendi. Você pode dizer a especialidade e a cidade, "
                "por exemplo: cardiologista em Salvador. Ou diga atendente."
            ),
            session_attributes=session_attrs
        )

    except Exception as exc:
        logger.exception("Erro inesperado no fulfillment (tipo=%s)", type(exc).__name__)
        session_attrs["gm_motivo_transbordo"] = "erro_tecnico"
        session_attrs["gm_resumo"] = "Falha técnica ao consultar Guia Médico; encaminhado para N1."
        return fechar_intencao(
            intent_name=intent_name,
            state="Failed",
            mensagem=(
                "Tivemos uma instabilidade momentânea ao consultar o Guia Médico. "
                "Vou transferir você para um atendente humano continuar seu atendimento."
            ),
            session_attributes=session_attrs,
            slots=slots
        )
