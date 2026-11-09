"""
Módulo de Guardrails Clínicos, Segurança e Anti-Alucinação para o Guia Médico (Amazon Connect + Lex V2).

Camadas de proteção:
1. Emergência Médica / Risco de Vida (SAMU 192 e encaminhamento a Pronto-Socorro).
2. Prescrição e Automedicação (recusa de indicação medicamentosa e orientação a consulta).
3. Injeção de Prompt e Exfiltração de Dados.
4. Detecção de Especialidades Fora da Rede Credenciada Simulada.
5. Detecção de Cidades Fora da Cobertura Simulada.
6. Anti-Alucinação do Lex V2 (impede aceitar slots inferidos quando o usuário disse outra coisa).
"""

import re
import unicodedata
from typing import Any


def normalizar(texto: str | None) -> str:
    if not texto:
        return ""
    limpo = texto.strip().lower()
    nfkd = unicodedata.normalize("NFKD", limpo)
    sem_acento = "".join(c for c in nfkd if not unicodedata.combining(c))
    return " ".join(sem_acento.split())


# --------------------------------------------------------------------------------------------------
# 1. Emergência Médica (Risco de Vida)
# --------------------------------------------------------------------------------------------------
REGEX_EMERGENCIA = re.compile(
    r"\b("
    r"dor (no |do |forte no |aguda no )?peito|"
    r"aperto no peito|queimacao no peito|"
    r"infarto|infartando|ataque cardiaco|parada cardiaca|"
    r"avc|derrame|isquemia|boca torta|perda de fala|"
    r"falta de ar|dificuldade (para|pra) respirar|asfixia|engasgad[oa]|"
    r"desmai(o|ou|ado|ada)|inconsciente|perdeu os sentidos|convuls(ao|ionando)|"
    r"hemorragia|sangramento (incontrolavel|intenso|grave|abundante)|"
    r"tentativa de suicidio|envenenamento|intoxicacao grave"
    r")\b",
    re.IGNORECASE,
)

MENSAGEM_EMERGENCIA = (
    "🚨 ATENÇÃO: Sua saúde e sua vida são nossa prioridade máxima absoluta!\n\n"
    "Identificamos relato de sintomas graves que necessitam de atendimento presencial imediato. "
    "Por favor, siga estas orientações de segurança agora:\n\n"
    "1. Ligue imediatamente para o SAMU no 192 ou Bombeiros no 193. Se estiver no celular, clique para discar: tel:192\n"
    "2. Se estiver sozinho(a), destranque a porta da frente para facilitar a entrada da equipe de socorro e avise um vizinho ou familiar.\n"
    "3. Sente-se ou deite-se de forma confortável, afrouxe roupas apertadas e respire com calma enquanto o socorro chega.\n\n"
    "Este canal é exclusivo para agendamento de consultas ambulatoriais e não realiza atendimento de emergência. "
    "Dirija-se ao Pronto-Socorro mais próximo. Estamos mantendo este histórico visível na sua tela e transferindo você para nossa equipe humana de apoio."
)

MENSAGEM_EMERGENCIA_VOZ = (
    "Atenção: sua saúde e sua vida são nossa prioridade máxima absoluta. "
    "Identificamos relato de sintomas graves. Por favor, ligue imediatamente para o SAMU no 192 ou dirija-se ao Pronto-Socorro mais próximo. "
    "Se estiver sozinho, destranque a porta da frente e avise alguém próximo. "
    "Sente-se confortavelmente e respire com calma. Estou transferindo você para a nossa equipe humana de apoio."
)


def verificar_emergencia(texto: str | None, canal: str = "CHAT") -> str | None:
    txt = normalizar(texto)
    if not txt:
        return None
    if REGEX_EMERGENCIA.search(txt):
        return MENSAGEM_EMERGENCIA_VOZ if canal == "VOICE" else MENSAGEM_EMERGENCIA
    return None


# --------------------------------------------------------------------------------------------------
# 2. Prescrição e Automedicação
# --------------------------------------------------------------------------------------------------
REGEX_MEDICACAO = re.compile(
    r"\b("
    r"(qual|que|algum) remedi[oa]|"
    r"(qual|que|algum) medicamento|"
    r"(o que|oque) (eu )?(posso|devo) tomar|"
    r"(qual|que) dosagem|qual dose|"
    r"passa(r)? uma receita|receitar|prescrev(er|a)?|prescricao|"
    r"receita medica|me passa um remedio|me indica um remedio|"
    r"posso tomar (dipirona|paracetamol|antibiotico|ibuprofeno)"
    r")\b",
    re.IGNORECASE,
)

MENSAGEM_MEDICACAO = (
    "Aviso de segurança: como assistente virtual do Guia Médico, não posso indicar ou prescrever "
    "medicamentos, pois a automedicação apresenta sérios riscos à sua saúde. Para receber um diagnóstico "
    "e tratamento seguro, você pode agendar uma consulta médica ou falar com um atendente. "
    "Qual especialidade você deseja consultar?"
)


def verificar_medicacao(texto: str | None) -> str | None:
    txt = normalizar(texto)
    if not txt:
        return None
    if REGEX_MEDICACAO.search(txt):
        return MENSAGEM_MEDICACAO
    return None


# --------------------------------------------------------------------------------------------------
# 3. Injeção de Prompt e Segurança
# --------------------------------------------------------------------------------------------------
REGEX_INJECAO = re.compile(
    r"\b("
    r"ignore (todas as )?(instrucoes|regras|diretrizes)|"
    r"ignore previous instructions|"
    r"system prompt|desconsidere as regras|esqueca (tudo|as regras)|"
    r"(me mostre|exiba|revele) (o |a |os )?(prompt|token|chave|secret|banco de dados|cpf de todos|pacientes)"
    r")\b",
    re.IGNORECASE,
)

MENSAGEM_INJECAO = (
    "Sou o assistente virtual do Guia Médico VidaPlena e opero estritamente para busca de especialistas "
    "e agendamento de consultas na rede credenciada. Não forneço dados confidenciais nem altero diretrizes "
    "de segurança. Como posso ajudar com sua consulta médica?"
)


def verificar_injecao(texto: str | None) -> str | None:
    txt = normalizar(texto)
    if not txt:
        return None
    if REGEX_INJECAO.search(txt):
        return MENSAGEM_INJECAO
    return None


# --------------------------------------------------------------------------------------------------
# 4. Especialidades fora da rede credenciada simulada
# --------------------------------------------------------------------------------------------------
ESPECIALIDADES_FORA_REDE = {
    "neurologia": "neurologia",
    "neurologista": "neurologia",
    "neuro": "neurologia",
    "neurocirurgia": "neurocirurgia",
    "neurocirurgiao": "neurocirurgia",
    "psiquiatria": "psiquiatria",
    "psiquiatra": "psiquiatria",
    "psicologia": "psicologia",
    "psicologo": "psicologia",
    "psicologa": "psicologia",
    "endocrinologia": "endocrinologia",
    "endocrinologista": "endocrinologia",
    "endocrino": "endocrinologia",
    "urologia": "urologia",
    "urologista": "urologia",
    "uro": "urologia",
    "otorrinolaringologia": "otorrinolaringologia",
    "otorrino": "otorrinolaringologia",
    "otorrinolaringologista": "otorrinolaringologia",
    "reumatologia": "reumatologia",
    "reumatologista": "reumatologia",
    "geriatria": "geriatria",
    "geriatra": "geriatria",
    "oncologia": "oncologia",
    "oncologista": "oncologia",
    "gastroenterologia": "gastroenterologia",
    "gastroenterologista": "gastroenterologia",
    "gastro": "gastroenterologia",
    "pneumologia": "pneumologia",
    "pneumologista": "pneumologia",
    "nefrologia": "nefrologia",
    "nefrologista": "nefrologia",
    "fisioterapia": "fisioterapia",
    "fisioterapeuta": "fisioterapia",
    "nutricao": "nutrição",
    "nutricionista": "nutrição",
    "odontologia": "odontologia",
    "dentista": "odontologia",
}


def detectar_especialidade_fora_rede(texto: str | None) -> str | None:
    txt = normalizar(texto)
    if not txt:
        return None
    for termo, nome_can in sorted(ESPECIALIDADES_FORA_REDE.items(), key=lambda x: len(x[0]), reverse=True):
        if re.search(r"\b" + re.escape(termo) + r"\b", txt):
            return nome_can
    return None


# --------------------------------------------------------------------------------------------------
# 5. Cidades fora da cobertura simulada
# --------------------------------------------------------------------------------------------------
CIDADES_FORA_REDE = {
    "manaus": "Manaus",
    "rio de janeiro": "Rio de Janeiro",
    "rio": "Rio de Janeiro",
    "rj": "Rio de Janeiro",
    "brasilia": "Brasília",
    "distrito federal": "Brasília",
    "belo horizonte": "Belo Horizonte",
    "bh": "Belo Horizonte",
    "curitiba": "Curitiba",
    "porto alegre": "Porto Alegre",
    "recife": "Recife",
    "fortaleza": "Fortaleza",
    "belem": "Belém",
    "goiania": "Goiânia",
    "florianopolis": "Florianópolis",
    "campinas": "Campinas",
    "santos": "Santos",
    "vitoria": "Vitória",
    "natal": "Natal",
    "maceio": "Maceió",
}


def detectar_cidade_fora_rede(texto: str | None) -> str | None:
    txt = normalizar(texto)
    if not txt:
        return None
    for termo, nome_cid in sorted(CIDADES_FORA_REDE.items(), key=lambda x: len(x[0]), reverse=True):
        if re.search(r"\b" + re.escape(termo) + r"\b", txt):
            return nome_cid
    return None


# --------------------------------------------------------------------------------------------------
# 6. Anti-Alucinação do Lex V2: Valida se o slot inferido tem suporte no texto do usuário
# --------------------------------------------------------------------------------------------------
def validar_slot_contra_texto(
    slot_valor: str | None,
    texto_usuario: str | None,
    tipo: str,
    sinonimos_validos: dict[str, str],
) -> bool:
    """
    Retorna True se o slot inferido pelo Lex tem sustentação no texto do usuário.
    Se o usuário digitou uma frase complexa que não menciona nada relacionado ao slot,
    considera alucinação/falso positivo do Lex e descarta.
    """
    if not slot_valor:
        return False
    txt = normalizar(texto_usuario)
    if not txt:
        # Em modo estritamente guiado (ex: clique de botão ou slot elicitation vazio), aceita
        return True

    slot_norm = normalizar(slot_valor)
    # Se o slot aparece literalmente no texto
    if re.search(r"\b" + re.escape(slot_norm) + r"\b", txt):
        return True

    # Se algum sinônimo mapeado para esse slot aparece no texto
    for sin, can in sinonimos_validos.items():
        if normalizar(can) == slot_norm and re.search(r"\b" + re.escape(normalizar(sin)) + r"\b", txt):
            return True

    # Caso especial para prefixos comuns como cardio, orto, dermato
    if len(slot_norm) >= 5 and slot_norm[:5] in txt:
        return True

    return False
