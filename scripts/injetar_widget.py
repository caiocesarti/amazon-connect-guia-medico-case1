#!/usr/bin/env python3
"""
Injetor Multiplataforma do Snippet do Communications Widget — Amazon Connect.
Suporta duas fontes para não expor IDs no repositório Git:
1. Variável de ambiente CONNECT_WIDGET_SNIPPET (ideal para build na Vercel / CI)
2. Arquivo local landing/widget-snippet.local.html (ignorado pelo .gitignore)

Inclui Camada de Proteção FinOps (Anti-Bot & Cota de 30 Mensagens por Visitante no Navegador)
para manter o consumo 100% dentro do AWS Free Tier durante os 15 dias de avaliação pública.
"""

import os
import re
import sys
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ROOT_DIR = Path(__file__).resolve().parent.parent
SNIPPET_LOCAL = ROOT_DIR / "landing" / "widget-snippet.local.html"
INDEX_FILE = ROOT_DIR / "landing" / "index.html"
LOADER_FILE = ROOT_DIR / "landing" / "connect-widget-loader.js"
PLACEHOLDER = "<!-- AMAZON_CONNECT_WIDGET_PLACEHOLDER -->"
SCRIPT_TAG_EXTERNA = '<script src="./connect-widget-loader.js" defer></script>'
MAX_MENSAGENS_NAVEGADOR = int(os.environ.get("MAX_WIDGET_MESSAGES_PER_VISITOR", "30"))


def obter_snippet() -> str | None:
    env_snippet = os.environ.get("CONNECT_WIDGET_SNIPPET", "").strip()
    if env_snippet:
        return env_snippet
    if SNIPPET_LOCAL.exists():
        return SNIPPET_LOCAL.read_text(encoding="utf-8").strip()
    return None


def gerar_codigo_loader_finops(snippet_original: str, limite_mensagens: int = 30) -> str:
    """
    Gera o arquivo JS externo (sem inline <script>, garantindo nota A+ no SecurityHeaders.com
    sem precisar de 'unsafe-inline' em script-src) envolvendo o snippet do Amazon Connect com:
    1. Bloqueio de WebDrivers / Crawlers automatizados (navigator.webdriver)
    2. Cota generosa de até 30 mensagens/interações por visitante no navegador (localStorage)
    """
    corpo_js = re.sub(r"^<script[^>]*>|</script>$", "", snippet_original.strip(), flags=re.IGNORECASE).strip()
    # O snippet oficial da AWS atribui `s=d.createElement(...)` sem declarar a variável.
    # Dentro do wrapper com 'use strict' isso gera ReferenceError e o widget não carrega.
    corpo_js = re.sub(r"(?<![\w$.])s\s*=\s*d\.createElement", "var s=d.createElement", corpo_js)

    # Garante que o nome do usuário seja exibido como 'Beneficiário' em vez do padrão em inglês 'Customer' da AWS
    if "customerDisplayName" not in corpo_js:
        corpo_js += """
  amazon_connect('customerDisplayName', function(callback) {
    callback('Beneficiário');
  });"""

    return f"""/* ==========================================================================
   PROTEÇÃO FINOPS & ANTI-BOT (LIMITE DE {limite_mensagens} MENSAGENS POR VISITANTE)
   Arquivo externo para compatibilidade total com CSP estrito (Grade A+ sem unsafe-inline).
   ========================================================================== */
(function() {{
  'use strict';
  var MAX_MSG = {limite_mensagens};
  var STORAGE_KEY = 'gm_aws_connect_msg_count_v1';

  // 1. Bloqueia crawlers e navegadores headless automatizados
  if (navigator.webdriver) {{
    console.warn('[FinOps Guard] Automação detectada. Widget AWS desativado; utilize o Simulador Local.');
    return;
  }}

  // 2. Verifica cota de mensagens por visitante no navegador
  var usadas = parseInt(localStorage.getItem(STORAGE_KEY) || '0', 10);
  if (usadas >= MAX_MSG) {{
    console.warn('[FinOps Guard] Limite de ' + MAX_MSG + ' mensagens atingido neste navegador.');
    return;
  }}

  // 3. Contabiliza envios de mensagens (Enter no widget) até o limite de {limite_mensagens}
  window.addEventListener('keydown', function(e) {{
    if (e.key === 'Enter' && !e.shiftKey) {{
      var atual = parseInt(localStorage.getItem(STORAGE_KEY) || '0', 10) + 1;
      localStorage.setItem(STORAGE_KEY, String(atual));
    }}
  }}, true);

  // 4. Inicializa o Communications Widget Oficial do Amazon Connect
  {corpo_js}
}})();
"""


def injetar():
    snippet = obter_snippet()
    if not snippet:
        print("[INFO] Nenhum snippet encontrado em CONNECT_WIDGET_SNIPPET ou landing/widget-snippet.local.html.")
        print("Mantendo landing/index.html no modo de pré-visualização limpa.")
        sys.exit(0)

    conteudo_index = INDEX_FILE.read_text(encoding="utf-8")

    if PLACEHOLDER not in conteudo_index:
        print("[AVISO] Placeholder não encontrado em landing/index.html (o widget já pode ter sido injetado).")
        sys.exit(0)

    codigo_js = gerar_codigo_loader_finops(snippet, limite_mensagens=MAX_MENSAGENS_NAVEGADOR)
    LOADER_FILE.write_text(codigo_js, encoding="utf-8")

    novo_conteudo = conteudo_index.replace(PLACEHOLDER, SCRIPT_TAG_EXTERNA)
    INDEX_FILE.write_text(novo_conteudo, encoding="utf-8")
    print(f"✅ Snippet do Amazon Connect compilado em landing/connect-widget-loader.js (Proteção FinOps: máx. {MAX_MENSAGENS_NAVEGADOR} msgs/visitante)!")
    print("⚠️  LEMBRETE DE SEGURANÇA: Não faça commit do connect-widget-loader.js nem do index.html modificado.")


if __name__ == "__main__":
    injetar()
