#!/usr/bin/env python3
"""
Sanitizador de Exports JSON do Amazon Connect e Amazon Lex V2.
Substitui automaticamente IDs de conta de 12 dígitos, regiões e UUIDs de ARNs
pelos placeholders padronizados (<ACCOUNT_ID>, <REGION>, <INSTANCE_ID>, <BOT_ID>).
"""

import re
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ROOT_DIR = Path(__file__).resolve().parent.parent

# Regexes de sanitização de ARNs da AWS
RE_CONNECT_INSTANCE = re.compile(
    r"arn:aws:connect:[a-z0-9-]+:\d{12}:instance/[a-f0-9-]{36}"
)
RE_LEX_BOT_ALIAS = re.compile(
    r"arn:aws:lex:[a-z0-9-]+:\d{12}:bot-alias/[A-Z0-9]+/[A-Z0-9]+"
)
RE_LAMBDA_FUNC = re.compile(
    r"arn:aws:lambda:[a-z0-9-]+:\d{12}:function:([a-zA-Z0-9-_]+)"
)
RE_IAM_ROLE = re.compile(
    r"arn:aws:iam::\d{12}:role/([^\s\"']+)"
)
RE_GENERIC_ARN_ACCOUNT = re.compile(
    r"(arn:aws:[a-z0-9-]+:)([a-z0-9-]+):(\d{12}):"
)


def sanitizar_texto(conteudo: str) -> str:
    texto = RE_CONNECT_INSTANCE.sub(
        "arn:aws:connect:<REGION>:<ACCOUNT_ID>:instance/<INSTANCE_ID>",
        conteudo
    )
    texto = RE_LEX_BOT_ALIAS.sub(
        "arn:aws:lex:<REGION>:<ACCOUNT_ID>:bot-alias/<BOT_ID>/<BOT_ALIAS_ID>",
        texto
    )
    texto = RE_LAMBDA_FUNC.sub(
        r"arn:aws:lambda:<REGION>:<ACCOUNT_ID>:function:\1",
        texto
    )
    texto = RE_IAM_ROLE.sub(
        r"arn:aws:iam::<ACCOUNT_ID>:role/\1",
        texto
    )
    texto = RE_GENERIC_ARN_ACCOUNT.sub(
        r"\1<REGION>:<ACCOUNT_ID>:",
        texto
    )
    return texto


def main():
    alvos = [
        *list((ROOT_DIR / "connect" / "flows").glob("*.json")),
        *list((ROOT_DIR / "lex").glob("*.json")),
    ]
    for arq in alvos:
        original = arq.read_text(encoding="utf-8")
        limpo = sanitizar_texto(original)
        if limpo != original:
            arq.write_text(limpo, encoding="utf-8")
            print(f"[SANITIZADO] {arq.relative_to(ROOT_DIR)}")
        else:
            print(f"[LIMPO]      {arq.relative_to(ROOT_DIR)}")


if __name__ == "__main__":
    main()
