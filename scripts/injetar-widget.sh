#!/usr/bin/env bash
# ==============================================================================
# Injetor Local do Snippet do Communications Widget — Amazon Connect
# ==============================================================================
# Substitui <!-- AMAZON_CONNECT_WIDGET_PLACEHOLDER --> em landing/index.html
# pelo conteúdo de landing/widget-snippet.local.html (que está no .gitignore).
#
# ATENÇÃO: Não faça commit do landing/index.html após injetar o snippet real!
# Para restaurar o placeholder antes do git commit, rode:
#   git checkout -- landing/index.html
# ==============================================================================

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SNIPPET_LOCAL="$ROOT_DIR/landing/widget-snippet.local.html"
INDEX_FILE="$ROOT_DIR/landing/index.html"

if [ ! -f "$SNIPPET_LOCAL" ]; then
  echo "[ERRO] Arquivo $SNIPPET_LOCAL não encontrado."
  echo "Copie landing/widget-snippet.example.html para landing/widget-snippet.local.html e cole o snippet real do Connect."
  exit 1
fi

python "$ROOT_DIR/scripts/injetar_widget.py"
