"""
Interpretação de linguagem natural (Chat e Voz) para o agendamento do Guia Médico.

Funções puras, sem dependência da AWS, que entendem como o beneficiário idoso
realmente fala ou digita:
- médico: "Mariana Rios", "Quero agendar com a doutora Mariana", "opção 1", "o primeiro"
- data:   "10/11/2026", "10/11", "dia 10", "10 de novembro", "dez de novembro", "a primeira data"
          (+ correção automática quando o AMAZON.Date inverte dia/mês: 2026-10-11 -> 2026-11-10)
- horário: "08:30", "8:30", "8h30", "8 horas e 30 minutos", "oito e meia", "às 10", "o primeiro horário"
"""

import re
from typing import Any

from busca import normalizar_texto

PALAVRAS_TITULO = {"dr", "dra", "doutor", "doutora", "ficticio", "ficticia", "medico", "medica"}

NUMEROS_POR_EXTENSO = {
    "zero": 0, "um": 1, "uma": 1, "dois": 2, "duas": 2, "tres": 3, "quatro": 4, "cinco": 5,
    "seis": 6, "sete": 7, "oito": 8, "nove": 9, "dez": 10, "onze": 11, "doze": 12, "treze": 13,
    "catorze": 14, "quatorze": 14, "quinze": 15, "dezesseis": 16, "dezessete": 17, "dezoito": 18,
    "dezenove": 19, "vinte": 20, "trinta": 30, "quarenta": 40, "cinquenta": 50,
}

MESES = {
    "janeiro": 1, "fevereiro": 2, "marco": 3, "abril": 4, "maio": 5, "junho": 6, "julho": 7,
    "agosto": 8, "setembro": 9, "outubro": 10, "novembro": 11, "dezembro": 12,
}

ORDINAIS = {
    "primeiro": 0, "primeira": 0, "segundo": 1, "segunda": 1, "terceiro": 2, "terceira": 2,
}

ANO_PADRAO = 2026


def _palavras(texto: str | None) -> list[str]:
    return re.findall(r"[a-z0-9]+", normalizar_texto(texto))


def converter_numeros_extenso(texto: str | None) -> str:
    """
    Converte números falados em dígitos ("oito e meia" -> "8 e 30", "vinte e um" -> "21",
    "dez de novembro" -> "10 de novembro"), facilitando o reconhecimento na Voz.
    """
    palavras = _palavras(texto)
    saida: list[str] = []
    i = 0
    while i < len(palavras):
        p = palavras[i]
        if p in NUMEROS_POR_EXTENSO:
            valor = NUMEROS_POR_EXTENSO[p]
            # "vinte e um", "trinta e cinco"
            if valor in (20, 30, 40, 50) and i + 2 < len(palavras) and palavras[i + 1] == "e" \
                    and palavras[i + 2] in NUMEROS_POR_EXTENSO and NUMEROS_POR_EXTENSO[palavras[i + 2]] < 10:
                valor += NUMEROS_POR_EXTENSO[palavras[i + 2]]
                i += 2
            saida.append(str(valor))
        elif p == "meia":
            saida.append("30")
        else:
            saida.append(p)
        i += 1
    return " ".join(saida)


# ----------------------------------------------------------------------------------------------
# Médico
# ----------------------------------------------------------------------------------------------
def tokens_nome_medico(nome: str | None) -> list[str]:
    """'Dra. Mariana Rios Fictícia' -> ['mariana', 'rios']"""
    return [t for t in _palavras(nome) if t not in PALAVRAS_TITULO and len(t) >= 3 and not t.isdigit()]


def pontuar_nome(texto: str | None, nome_medico: str | None) -> int:
    """Quantos tokens do nome do médico aparecem na fala do usuário (aceita 'marianarios' colado)."""
    tokens_med = tokens_nome_medico(nome_medico)
    if not tokens_med:
        return 0
    palavras_usuario = set(_palavras(texto))
    pontos = sum(1 for t in tokens_med if t in palavras_usuario)
    if pontos == 0:
        colado = "".join(_palavras(texto))
        if "".join(tokens_med) in colado:
            pontos = len(tokens_med)
    return pontos


def escolher_por_ordem(texto: str | None, opcoes_ids: list[str], aceitar_numero_solto: bool) -> str | None:
    """Reconhece 'opção 1', 'o primeiro', 'número 2' (e '1' sozinho quando o bot acabou de listar)."""
    if not opcoes_ids:
        return None
    palavras = converter_numeros_extenso(texto).split()
    if not palavras:
        return None
    for idx, p in enumerate(palavras):
        if p in ORDINAIS and ORDINAIS[p] < len(opcoes_ids):
            return opcoes_ids[ORDINAIS[p]]
        if p in ("opcao", "numero") and idx + 1 < len(palavras) and palavras[idx + 1].isdigit():
            n = int(palavras[idx + 1])
            if 1 <= n <= len(opcoes_ids):
                return opcoes_ids[n - 1]
    if aceitar_numero_solto and len(palavras) <= 2 and palavras[-1].isdigit():
        n = int(palavras[-1])
        if 1 <= n <= len(opcoes_ids):
            return opcoes_ids[n - 1]
    return None


# ----------------------------------------------------------------------------------------------
# Data
# ----------------------------------------------------------------------------------------------
def _iso(ano: int, mes: int, dia: int) -> str | None:
    if 1 <= mes <= 12 and 1 <= dia <= 31:
        return f"{ano:04d}-{mes:02d}-{dia:02d}"
    return None


def extrair_data_texto(texto: str | None) -> str | None:
    """
    Extrai uma data explícita da fala/texto em padrão brasileiro e devolve 'YYYY-MM-DD'.
    Aceita: 10/11/2026, 10-11-2026, 10/11, 2026-11-10, '10 de novembro', 'dez de novembro'.
    """
    if not texto:
        return None
    bruto = str(texto)
    m = re.search(r"\b(\d{4})-(\d{1,2})-(\d{1,2})\b", bruto)
    if m:
        return _iso(int(m.group(1)), int(m.group(2)), int(m.group(3)))
    m = re.search(r"\b(\d{1,2})[/.-](\d{1,2})[/.-](\d{4})\b", bruto)
    if m:
        return _iso(int(m.group(3)), int(m.group(2)), int(m.group(1)))
    m = re.search(r"\b(\d{1,2})/(\d{1,2})\b", bruto)
    if m:
        return _iso(ANO_PADRAO, int(m.group(2)), int(m.group(1)))
    convertido = converter_numeros_extenso(bruto)
    m = re.search(r"\b(\d{1,2}) de (" + "|".join(MESES) + r")(?: de (\d{4}))?\b", convertido)
    if m:
        ano = int(m.group(3)) if m.group(3) else ANO_PADRAO
        return _iso(ano, MESES[m.group(2)], int(m.group(1)))
    return None


def resolver_data_disponivel(texto: str | None, datas_disponiveis: list[str], etapa_data: bool) -> str | None:
    """
    Resolve a data escolhida comparando com a agenda real do médico.
    Quando o bot acabou de perguntar a data (etapa_data=True), aceita formas curtas:
    'dia 10', '10', 'a primeira', 'segunda data'.
    """
    if not texto or not datas_disponiveis:
        return None
    explicita = extrair_data_texto(texto)
    if explicita:
        if explicita in datas_disponiveis:
            return explicita
        # AMAZON.Date (padrão americano) pode inverter 10/11 -> 2026-10-11; desfaz a inversão.
        a, m, d = explicita.split("-")
        invertida = f"{a}-{d}-{m}"
        if invertida in datas_disponiveis:
            return invertida
        return explicita  # data válida, mas fora da agenda (o fluxo avisa e mostra as disponíveis)

    if not etapa_data:
        return None

    palavras = converter_numeros_extenso(texto).split()
    for p in palavras:
        if p in ORDINAIS and ORDINAIS[p] < len(datas_disponiveis):
            return datas_disponiveis[ORDINAIS[p]]
    numeros = [int(p) for p in palavras if p.isdigit() and 1 <= int(p) <= 31]
    if numeros:
        dia = numeros[0]
        for d in datas_disponiveis:
            if int(d.split("-")[2]) == dia:
                return d
    return None


# ----------------------------------------------------------------------------------------------
# Horário
# ----------------------------------------------------------------------------------------------
def _hhmm(h: int, m: int) -> str | None:
    if 0 <= h <= 23 and 0 <= m <= 59:
        return f"{h:02d}:{m:02d}"
    return None


def extrair_horario_texto(texto: str | None, etapa_horario: bool) -> str | None:
    """
    Extrai horário em 'HH:MM'. Formas explícitas sempre aceitas: 08:30, 8:30, 8h30, 8h,
    '8 horas e 30 minutos', 'às 10'. Formas soltas só na etapa de horário: 'oito e meia', '10'.
    """
    if not texto:
        return None
    bruto = str(texto)
    m = re.search(r"\b(\d{1,2}):(\d{2})(?::\d{2})?\b", bruto)
    if m:
        return _hhmm(int(m.group(1)), int(m.group(2)))
    convertido = converter_numeros_extenso(bruto)
    m = re.search(r"\b(\d{1,2}) ?h(?:oras?)?(?: e)? ?(\d{1,2})?(?: minutos?)?\b", convertido)
    if m:
        return _hhmm(int(m.group(1)), int(m.group(2) or 0))
    m = re.search(r"\bas (\d{1,2})(?: e (\d{1,2}))?\b", convertido)
    if m:
        return _hhmm(int(m.group(1)), int(m.group(2) or 0))
    if etapa_horario:
        m = re.search(r"\b(\d{1,2}) e (\d{1,2})\b", convertido)
        if m:
            return _hhmm(int(m.group(1)), int(m.group(2)))
        numeros = [p for p in convertido.split() if p.isdigit()]
        if len(numeros) == 1:
            return _hhmm(int(numeros[0]), 0)
    return None


def resolver_horario_disponivel(texto: str | None, horarios_dia: list[str], etapa_horario: bool) -> str | None:
    """Resolve o horário comparando com os horários livres do dia ('o primeiro horário' também vale)."""
    if not texto:
        return None
    if etapa_horario and horarios_dia:
        for p in converter_numeros_extenso(texto).split():
            if p in ORDINAIS and ORDINAIS[p] < len(horarios_dia):
                return horarios_dia[ORDINAIS[p]]
    hr = extrair_horario_texto(texto, etapa_horario)
    if hr and horarios_dia and hr not in horarios_dia:
        # "2 e meia" falado pode significar 14:30
        h, m = hr.split(":")
        tarde = _hhmm(int(h) + 12, int(m)) if int(h) < 12 else None
        if tarde and tarde in horarios_dia:
            return tarde
    return hr


def coletar_textos_usuario(event: dict[str, Any]) -> list[str]:
    """
    Retorna o que o usuário disse/digitou NESTE turno: inputTranscript (chat e voz) ou,
    na falta dele, a transcrição principal de voz (transcriptions[0]).
    Os slots NÃO entram aqui porque carregam valores de turnos anteriores.
    """
    textos: list[str] = []

    def _add(v: Any) -> None:
        if isinstance(v, str) and v.strip() and v.strip() not in textos:
            textos.append(v.strip())

    _add(event.get("inputTranscript"))
    transcricoes = event.get("transcriptions") or []
    if transcricoes and isinstance(transcricoes[0], dict):
        _add(transcricoes[0].get("transcription"))
    return textos
