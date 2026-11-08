#!/usr/bin/env python3
"""
Script de validação e resumo estatístico do dataset do Guia Médico (Case 1 - Amazon Connect).
Verifica a integridade dos dados simulados, campos obrigatórios, unicidade e formatos.
"""

import json
import re
import sys
from pathlib import Path
from collections import defaultdict

# Garante saída compatível com terminais Windows/CP1252 e UTF-8
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


DATASET_PATH = Path(__file__).resolve().parent.parent / "data" / "guia-medico.json"

REQUIRED_FIELDS = [
    "id",
    "nome",
    "crm",
    "especialidade",
    "especialidade_norm",
    "cidade",
    "cidade_norm",
    "uf",
    "endereco",
    "telefone",
    "disponibilidade",
    "aceita_novos_pacientes"
]

DATE_REGEX = re.compile(r"^\d{4}-\d{2}-\d{2}$")
TIME_REGEX = re.compile(r"^(?:[01]\d|2[0-3]):[0-5]\d$")


def validar_dataset():
    if not DATASET_PATH.exists():
        print(f"[ERRO] Arquivo não encontrado: {DATASET_PATH}")
        sys.exit(1)

    with open(DATASET_PATH, "r", encoding="utf-8") as f:
        try:
            data = json.load(f)
        except json.JSONDecodeError as e:
            print(f"[ERRO] Falha ao decodificar JSON: {e}")
            sys.exit(1)

    erros = []
    avisos = []

    versao = data.get("versao")
    aviso_legal = data.get("aviso")
    especialistas = data.get("especialistas", [])

    if not versao or not aviso_legal:
        erros.append("Metadados 'versao' ou 'aviso' ausentes no topo do arquivo.")

    if not (25 <= len(especialistas) <= 40):
        erros.append(f"Quantidade de especialistas fora do recomendado (25-40): encontrado {len(especialistas)}.")

    ids_vistos = set()
    cidades = set()
    especialidades = set()
    cidade_esp_map = defaultdict(lambda: defaultdict(int))
    total_horarios = 0

    for idx, esp in enumerate(especialistas, start=1):
        # Validação de campos obrigatórios
        for campo in REQUIRED_FIELDS:
            if campo not in esp:
                erros.append(f"Especialista #{idx} ({esp.get('id', 'sem-id')}): campo obrigatório '{campo}' ausente.")

        esp_id = esp.get("id")
        if esp_id in ids_vistos:
            erros.append(f"ID duplicado encontrado: {esp_id}")
        else:
            ids_vistos.add(esp_id)

        # Validação da normalização
        cidade = esp.get("cidade", "")
        cidade_norm = esp.get("cidade_norm", "")
        esp_nome = esp.get("especialidade", "")
        esp_norm = esp.get("especialidade_norm", "")

        if not cidade_norm.islower():
            erros.append(f"ID {esp_id}: cidade_norm '{cidade_norm}' deve ser minúscula.")
        if not esp_norm.islower():
            erros.append(f"ID {esp_id}: especialidade_norm '{esp_norm}' deve ser minúscula.")

        # Validação de disponibilidade
        disponibilidade = esp.get("disponibilidade", [])
        if not isinstance(disponibilidade, list) or len(disponibilidade) == 0:
            erros.append(f"ID {esp_id}: disponibilidade deve conter ao menos uma data com horários.")
        else:
            for item in disponibilidade:
                dt = item.get("data", "")
                if not DATE_REGEX.match(dt):
                    erros.append(f"ID {esp_id}: data inválida '{dt}' (esperado YYYY-MM-DD).")
                hrs = item.get("horarios", [])
                if not isinstance(hrs, list) or len(hrs) == 0:
                    erros.append(f"ID {esp_id}: data {dt} não possui horários válidos.")
                for hr in hrs:
                    if not TIME_REGEX.match(hr):
                        erros.append(f"ID {esp_id}: horário inválido '{hr}' (esperado HH:MM).")
                    total_horarios += 1

        cidades.add(cidade)
        especialidades.add(esp_nome)
        cidade_esp_map[cidade][esp_nome] += 1

    # Verificar cobertura de especialidades mínimas exigidas
    especialidades_minimas = {
        "Cardiologia", "Ortopedia", "Dermatologia", "Pediatria",
        "Ginecologia", "Oftalmologia", "Clínica Geral"
    }
    especialidades_encontradas = {esp.title() for esp in especialidades}
    faltantes = {e for e in especialidades_minimas if not any(e.lower() == x.lower() for x in especialidades)}
    if faltantes:
        erros.append(f"Especialidades mínimas ausentes no dataset: {faltantes}")

    # Relatório
    print("=" * 65)
    print("  RELATÓRIO DE VALIDAÇÃO: GUIA MÉDICO DATASET")
    print("=" * 65)
    print(f"Total de especialistas: {len(especialistas)}")
    print(f"Total de cidades:       {len(cidades)}")
    print(f"Total de especialidades: {len(especialidades)}")
    print(f"Total de slots/horários: {total_horarios}")
    print("-" * 65)
    print("Distribuição por Cidade:")
    for cid in sorted(cidades):
        total_cid = sum(cidade_esp_map[cid].values())
        print(f"  • {cid:20} -> {total_cid:2} médico(s)")

    print("-" * 65)
    print("Distribuição por Especialidade:")
    esp_totais = defaultdict(int)
    for cid, esps in cidade_esp_map.items():
        for esp, count in esps.items():
            esp_totais[esp] += count
    for esp in sorted(esp_totais.keys()):
        print(f"  • {esp:20} -> {esp_totais[esp]:2} profissional(is)")

    print("-" * 65)
    print("Casos de borda identificados (para testes de fallback/transbordo):")
    for cid in sorted(cidades):
        for req_esp in sorted(especialidades_minimas):
            count = cidade_esp_map[cid].get(req_esp, 0)
            if count == 0:
                print(f"  [Sem cobertura]     {cid} não possui {req_esp} cadastrado(a).")
            elif count == 1:
                print(f"  [Profissional único] {cid} possui apenas 1 profissional de {req_esp}.")

    print("=" * 65)

    if erros:
        print(f"\n[FALHA] Foram encontrados {len(erros)} erro(s):")
        for err in erros:
            print(f"  ❌ {err}")
        sys.exit(1)
    else:
        print("\n✅ Dataset 100% VÁLIDO! Todos os testes de conformidade passaram.")
        sys.exit(0)


if __name__ == "__main__":
    validar_dataset()
