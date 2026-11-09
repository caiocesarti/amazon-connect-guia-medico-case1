#!/usr/bin/env bash
# ==============================================================================
# Verificador de Segredos e Identificadores AWS — Guia Médico Amazon Connect
# ==============================================================================
# Uso:
#   bash scripts/verificar-segredos.sh
#
# Retorna código 0 se nenhum padrão sensível for encontrado, ou 1 caso detecte:
# - IDs de conta AWS de 12 dígitos
# - ARNs reais (arn:aws:...) sem placeholders
# - Chaves de acesso AWS (AKIA..., ASIA...)
# - Domínios reais do CloudFront (*.cloudfront.net)
# - E-mails pessoais
# - Arquivo local do widget (landing/widget-snippet.local.html)
# ==============================================================================

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT_DIR"

FALHOU=0

# Arquivos/pastas ignorados na varredura
EXCLUDE_ARGS=(
  --exclude-dir=".git"
  --exclude-dir=".agent"
  --exclude-dir="node_modules"
  --exclude-dir="__pycache__"
  --exclude-dir=".pytest_cache"
  --exclude-dir=".venv"
  --exclude-dir="venv"
  --exclude="verificar-segredos.sh"
  --exclude="*.png"
  --exclude="*.jpg"
  --exclude="*.jpeg"
  --exclude="*.gif"
  --exclude="*.ico"
  --exclude="*.pdf"
  --exclude="*.webp"
  --exclude="*.svg"
  --exclude="*.zip"
)

echo "=================================================================="
echo " Iniciando varredura de segredos e IDs AWS no repositório..."
echo "=================================================================="

# 1. Verificar se arquivos locais proibidos estão rastreados ou presentes no stage
if [ -f "landing/widget-snippet.local.html" ]; then
  if git ls-files --error-unmatch "landing/widget-snippet.local.html" >/dev/null 2>&1; then
    echo "[ERRO] O arquivo landing/widget-snippet.local.html está rastreado pelo Git!"
    FALHOU=1
  fi
fi

if [ -f ".env" ]; then
  if git ls-files --error-unmatch ".env" >/dev/null 2>&1; then
    echo "[ERRO] O arquivo .env está rastreado pelo Git!"
    FALHOU=1
  fi
fi

# 2. Chaves de acesso AWS (AKIA / ASIA + 16 caracteres alfanuméricos maiúsculos)
PREFIX_AK="AK""IA"
PREFIX_AS="AS""IA"
if grep -RInE "(${PREFIX_AK}|${PREFIX_AS})[0-9A-Z]{16}" "${EXCLUDE_ARGS[@]}" . ; then
  echo "[ERRO] Possível Access Key AWS (${PREFIX_AK}/${PREFIX_AS}) encontrada acima!"
  FALHOU=1
fi

# 3. ARNs reais da AWS (que não usam placeholders como <REGION> ou <ACCOUNT_ID>)
PREFIX_ARN="arn:aws:"
if grep -RInE "${PREFIX_ARN}[a-z0-9-]+:[a-z0-9-]*:[0-9]{12}:" "${EXCLUDE_ARGS[@]}" . ; then
  echo "[ERRO] ARN real com ID de conta de 12 dígitos encontrado acima! Use <ACCOUNT_ID> e <REGION>."
  FALHOU=1
fi

# 4. IDs de conta AWS isolados (12 dígitos seguidos fora de protocolos fictícios)
if grep -RInE "(^|[^0-9])[0-9]{12}([^0-9]|$)" "${EXCLUDE_ARGS[@]}" . ; then
  echo "[ERRO] Sequência de 12 dígitos (possível AWS Account ID) encontrada acima! Use <ACCOUNT_ID>."
  FALHOU=1
fi

# 5. Domínios reais de distribuição CloudFront (ex: d111111abcdef8.cloudfront.net)
if grep -RInE "d[a-z0-9]{10,20}\.cloudfront\.net" "${EXCLUDE_ARGS[@]}" . ; then
  echo "[ERRO] Domínio real do CloudFront encontrado acima! Use <CLOUDFRONT_DISTRIBUTION_DOMAIN>."
  FALHOU=1
fi

# 6. E-mails pessoais (ignorando domínios fictícios de exemplo como @exemplo.com / @example.com)
if grep -RInE "[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}" "${EXCLUDE_ARGS[@]}" . | grep -vE "@(exemplo\.com|example\.com|operadora-ficticia\.com\.br)" ; then
  echo "[ERRO] Possível endereço de e-mail real encontrado acima!"
  FALHOU=1
fi

echo "------------------------------------------------------------------"
if [ "$FALHOU" -eq 0 ]; then
  echo "[OK] Nenhum segredo, ARN real ou ID de conta foi encontrado."
  exit 0
else
  echo "[FALHA] Corrija os itens apontados acima antes de fazer commit."
  exit 1
fi
