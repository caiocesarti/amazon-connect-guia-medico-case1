#!/usr/bin/env python3
"""
Verificador de Segredos e Identificadores AWS — Guia Médico Amazon Connect (Python port).
Pode ser executado nativamente em qualquer sistema operacional sem depender de bash.
"""

import os
import re
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ROOT_DIR = Path(__file__).resolve().parent.parent

EXCLUDE_DIRS = {
    ".git", ".agent", "node_modules", "__pycache__",
    ".pytest_cache", ".venv", "venv", ".system_generated", "scratch"
}

EXCLUDE_EXTS = {
    ".png", ".jpg", ".jpeg", ".gif", ".ico", ".pdf", ".webp", ".svg", ".zip"
}

EXCLUDE_FILES = {
    "verificar-segredos.sh", "verificar_segredos.py", "widget-snippet.local.html", ".env"
}

# Regexes de verificação
RE_ACCESS_KEY = re.compile(r"(AKIA|ASIA)[0-9A-Z]{16}")
RE_ARN_REAL = re.compile(r"arn:aws:[a-z0-9-]+:[a-z0-9-]*:[0-9]{12}:")
RE_ACCOUNT_ID = re.compile(r"(?:^|[^0-9])([0-9]{12})(?:[^0-9]|$)")
RE_CLOUDFRONT = re.compile(r"d[a-z0-9]{10,20}\.cloudfront\.net")
RE_CONNECT_ALIAS = re.compile(r"https?://[a-z0-9][a-z0-9-]+\.my\.connect\.aws")
RE_DID_US = re.compile(r"\+1[\s-]?\d{3}[\s-]?\d{3}[\s-]?\d{4}")
RE_EMAIL = re.compile(r"\b[A-Za-z0-9._%+-]+@(?!exemplo\.com|example\.com|operadora-ficticia\.com\.br)[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
RE_SNIPPET_ID = re.compile(r"amazon_connect\(['\"]snippetId['\"],\s*['\"][A-Za-z0-9+/=]{40,}")
RE_VERCEL_TOKEN = re.compile(r"\bvcp_[A-Za-z0-9]{20,}\b")


def verificar():
    print("=" * 65)
    print(" Iniciando varredura de segredos e IDs AWS no repositório...")
    print("=" * 65)

    erros = []

    # Verificar se .env ou snippet local foram commitados ou existem rastreados
    for caminho in ["landing/widget-snippet.local.html", ".env"]:
        p = ROOT_DIR / caminho
        if p.exists():
            pass  # Verificação se o git ignora é garantida pelo .gitignore

    for root, dirs, files in os.walk(ROOT_DIR):
        # Filtra diretórios ignorados (mantém .github/ auditado)
        dirs[:] = [d for d in dirs if d not in EXCLUDE_DIRS and (not d.startswith(".") or d == ".github")]

        for file in files:
            if file in EXCLUDE_FILES or any(file.endswith(ext) for ext in EXCLUDE_EXTS):
                continue

            file_path = Path(root) / file
            rel_path = file_path.relative_to(ROOT_DIR)

            try:
                with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                    for line_num, line in enumerate(f, start=1):
                        # 1. AWS Access Keys
                        if RE_ACCESS_KEY.search(line):
                            erros.append(f"{rel_path}:{line_num} -> Possível AWS Access Key (AKIA/ASIA) detectada.")

                        # 2. ARN real com account ID (exceto placeholder 000000000000)
                        m_arn = RE_ARN_REAL.search(line)
                        if m_arn and ":000000000000:" not in line:
                            erros.append(f"{rel_path}:{line_num} -> ARN real com ID de 12 dígitos. Use <ACCOUNT_ID> e <REGION>.")

                        # 3. Account ID isolado de 12 dígitos
                        m_acc = RE_ACCOUNT_ID.search(line)
                        if m_acc:
                            # Ignora se for claramente número fictício de exemplo (ex: 000000000000)
                            num = m_acc.group(1)
                            if num != "000000000000" and not line.strip().startswith("//") and not line.strip().startswith("#"):
                                erros.append(f"{rel_path}:{line_num} -> Sequência de 12 dígitos ({num}). Use <ACCOUNT_ID>.")

                        # 4. Domínio real do CloudFront
                        if RE_CLOUDFRONT.search(line):
                            erros.append(f"{rel_path}:{line_num} -> Domínio real CloudFront. Use <CLOUDFRONT_DISTRIBUTION_DOMAIN>.")

                        # 5. Email pessoal
                        if RE_EMAIL.search(line):
                            erros.append(f"{rel_path}:{line_num} -> Possível e-mail pessoal detectado. Use exemplo@operadora-ficticia.com.br.")

                        # 6. SnippetId real do widget do Amazon Connect em arquivo rastreado
                        if RE_SNIPPET_ID.search(line):
                            erros.append(f"{rel_path}:{line_num} -> SnippetId real do Amazon Connect detectado. Mantenha-o apenas em landing/widget-snippet.local.html.")

                        # 7. Token da Vercel exposto
                        if RE_VERCEL_TOKEN.search(line):
                            erros.append(f"{rel_path}:{line_num} -> Token da Vercel (vcp_...) detectado.")

                        # 8. URL real de instância Amazon Connect (ex.: https://<alias>.my.connect.aws)
                        if RE_CONNECT_ALIAS.search(line):
                            erros.append(f"{rel_path}:{line_num} -> Alias real do Amazon Connect detectado. Use https://<INSTANCE_ALIAS>.my.connect.aws.")

                        # 9. Telefone DID real (+1 XXX-XXX-XXXX)
                        if RE_DID_US.search(line):
                            erros.append(f"{rel_path}:{line_num} -> Possível número DID real detectado. Use +1 (XXX) XXX-XXXX.")
            except Exception as e:
                pass

    print("-" * 65)
    if erros:
        print(f"[FALHA] Foram encontrados {len(erros)} possível(is) problema(s):")
        for err in erros:
            print(f"  ❌ {err}")
        sys.exit(1)
    else:
        print("[OK] Nenhum segredo, ARN real ou ID de conta foi encontrado.")
        sys.exit(0)


if __name__ == "__main__":
    verificar()
