#!/usr/bin/env python3
"""
Gerador do pacote ZIP oficial de importação do Amazon Lex V2 (formato LexJson).
Lê `lex/bot-export.json` e `lex/slot-types.json` e produz `lex/GuiaMedicoBot-LexV2-Import.zip`
pronto para ser importado diretamente no console do Amazon Lex V2 (Bots -> Actions -> Import).
"""

import json
import sys
import zipfile
from pathlib import Path
from typing import Any

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ROOT_DIR = Path(__file__).resolve().parent.parent
LEX_DIR = ROOT_DIR / "lex"
BOT_EXPORT_JSON = LEX_DIR / "bot-export.json"
SLOT_TYPES_JSON = LEX_DIR / "slot-types.json"
OUTPUT_ZIP = LEX_DIR / "GuiaMedicoBot-LexV2-Import.zip"

# Identificadores determinísticos de 10 caracteres alfanuméricos maiúsculos exigidos pelo schema LexJson
INTENT_IDS = {
    "ConsultarEspecialidade": "INTCONESP1",
    "BuscarPorLocalidade": "INTBUSLOC2",
    "AgendarConsulta": "INTAGDCON3",
    "AtendenteHumano": "INTATNHUM4",
    "FallbackIntent": "FALLBCKINT",
}

SLOT_TYPE_IDS = {
    "Especialidade": "STESPECIAL",
    "Cidade": "STCIDADEBR",
}

SLOT_IDS = {
    ("ConsultarEspecialidade", "especialidade"): "SLTCEESP01",
    ("BuscarPorLocalidade", "especialidade"): "SLTBLESP01",
    ("BuscarPorLocalidade", "cidade"): "SLTBLCID02",
    ("AgendarConsulta", "especialidade"): "SLTAGESP01",
    ("AgendarConsulta", "cidade"): "SLTAGCID02",
    ("AgendarConsulta", "profissional_id"): "SLTAGPRF03",
    ("AgendarConsulta", "data"): "SLTAGDAT04",
    ("AgendarConsulta", "horario"): "SLTAGHOR05",
}


def _montar_message_group(texto: str) -> list[dict[str, Any]]:
    return [
        {
            "message": {
                "ssmlMessage": None,
                "customPayload": None,
                "plainTextMessage": {"value": texto},
                "imageResponseCard": None,
            },
            "variations": None,
        }
    ]


def _extrair_texto_prompt(prompt_spec: dict[str, Any]) -> str:
    grupos = prompt_spec.get("messageGroupsList") or prompt_spec.get("messageGroupList") or []
    for g in grupos:
        val = g.get("message", {}).get("plainTextMessage", {}).get("value")
        if val:
            return val
    return ""


def gerar_zip() -> Path:
    bot_ref = json.loads(BOT_EXPORT_JSON.read_text(encoding="utf-8"))["bot"]
    slot_types_ref = json.loads(SLOT_TYPES_JSON.read_text(encoding="utf-8"))["slotTypes"]

    bot_name = bot_ref["botName"]
    locale_ref = bot_ref["botLocales"][0]
    locale_id = locale_ref["localeId"]

    arquivos_zip: dict[str, dict[str, Any]] = {}

    # 1. Manifest.json na raiz do arquivo ZIP
    arquivos_zip["Manifest.json"] = {
        "metaData": {
            "schemaVersion": "1",
            "resourceType": "BOT",
            "fileFormat": "LexJson",
        }
    }

    # 2. GuiaMedicoBot/Bot.json
    arquivos_zip[f"{bot_name}/Bot.json"] = {
        "name": bot_name,
        "version": "DRAFT",
        "description": bot_ref.get("description"),
        "identifier": "GUIAMEDBOT",
        "dataPrivacy": {"childDirected": False},
        "idleSessionTTLInSeconds": bot_ref.get("idleSessionTTLInSeconds", 300),
    }

    # 3. GuiaMedicoBot/BotLocales/pt_BR/BotLocale.json
    voice = locale_ref.get("voiceSettings", {})
    arquivos_zip[f"{bot_name}/BotLocales/{locale_id}/BotLocale.json"] = {
        "name": "Portuguese (Brazil)",
        "identifier": locale_id,
        "version": None,
        "description": locale_ref.get("description"),
        "voiceSettings": {
            "engine": voice.get("engine", "neural"),
            "voiceId": voice.get("voiceId", "Camila"),
        },
        "nluConfidenceThreshold": locale_ref.get("nluConfidenceThreshold", 0.4),
    }

    # 4. Custom SlotTypes (Especialidade e Cidade com todos os sinônimos)
    for st in slot_types_ref:
        st_name = st["slotTypeName"]
        valores_formatados = []
        for item in st.get("slotTypeValues", []):
            sinonimos = item.get("synonyms")
            valores_formatados.append(
                {
                    "synonyms": sinonimos if sinonimos else None,
                    "sampleValue": {"value": item["sampleValue"]["value"]},
                }
            )

        arquivos_zip[f"{bot_name}/BotLocales/{locale_id}/SlotTypes/{st_name}/SlotType.json"] = {
            "name": st_name,
            "identifier": SLOT_TYPE_IDS.get(st_name, "STCUSTOM01"),
            "description": st.get("description"),
            "slotTypeValues": valores_formatados,
            "parentSlotTypeSignature": None,
            "valueSelectionSetting": {
                "resolutionStrategy": st.get("valueSelectionSetting", {}).get(
                    "resolutionStrategy", "TOP_RESOLUTION"
                ),
                "regexFilter": None,
            },
        }

    # 5. Intents e Slots
    for intent in locale_ref.get("intents", []):
        intent_name = intent["intentName"]
        is_fallback = intent_name == "FallbackIntent"

        # Confirmation setting (AgendarConsulta)
        confirm_ref = intent.get("intentConfirmationSetting")
        intent_confirmation = None
        if confirm_ref:
            prompt_txt = _extrair_texto_prompt(confirm_ref.get("promptSpecification", {}))
            decline_txt = _extrair_texto_prompt(confirm_ref.get("declinationResponse", {}))
            max_retries = confirm_ref.get("promptSpecification", {}).get("maxRetries", 2)
            intent_confirmation = {
                "isActive": True,
                "declinationResponse": {
                    "allowInterrupt": True,
                    "messageGroupsList": _montar_message_group(decline_txt),
                },
                "promptSpecification": {
                    "allowInterrupt": True,
                    "messageGroupsList": _montar_message_group(prompt_txt),
                    "maxRetries": max_retries,
                },
            }

        # Closing setting (AtendenteHumano)
        closing_ref = intent.get("intentClosingSetting")
        intent_closing = None
        if closing_ref:
            closing_txt = _extrair_texto_prompt(closing_ref.get("closingResponse", {}))
            intent_closing = {
                "isActive": True,
                "closingResponse": {
                    "allowInterrupt": True,
                    "messageGroupsList": _montar_message_group(closing_txt),
                },
            }

        # Code hooks: ativamos DialogCodeHook e FulfillmentCodeHook para que a Lambda gerencie
        # toda a máquina de estados conversacional (inclusive em FallbackIntent e AtendenteHumano).
        fulfillment_enabled = intent.get("fulfillmentCodeHook", {}).get("enabled", True)
        if is_fallback:
            dialog_hook = {"enabled": True}
            fulfillment_hook = {
                "fulfillmentUpdatesSpecification": None,
                "postFulfillmentStatusSpecification": None,
                "enabled": True,
            }
        else:
            dialog_hook = {"enabled": True}
            fulfillment_hook = {
                "fulfillmentUpdatesSpecification": None,
                "postFulfillmentStatusSpecification": None,
                "enabled": bool(fulfillment_enabled or intent_name == "AtendenteHumano"),
            }

        utterances = intent.get("sampleUtterances") if not is_fallback else None
        slot_priorities = [
            {"priority": sp["priority"], "slotName": sp["slotName"]}
            for sp in intent.get("slotPriorities", [])
        ]

        intent_json = {
            "name": intent_name,
            "identifier": INTENT_IDS[intent_name],
            "description": intent.get("description"),
            "parentIntentSignature": intent.get("parentIntentSignature"),
            "sampleUtterances": utterances,
            "intentConfirmationSetting": intent_confirmation,
            "intentClosingSetting": intent_closing,
            "inputContexts": None,
            "outputContexts": None,
            "kendraConfiguration": None,
            "dialogCodeHook": dialog_hook,
            "fulfillmentCodeHook": fulfillment_hook,
            "slotPriorities": slot_priorities,
        }

        base_intent_dir = f"{bot_name}/BotLocales/{locale_id}/Intents/{intent_name}"
        arquivos_zip[f"{base_intent_dir}/Intent.json"] = intent_json

        # Slots da intenção
        for slot in intent.get("slots", []):
            slot_name = slot["slotName"]
            elicitation = slot["valueElicitationSetting"]
            prompt_spec = elicitation["promptSpecification"]
            prompt_txt = _extrair_texto_prompt(prompt_spec)
            max_retries = prompt_spec.get("maxRetries", 2)

            slot_json = {
                "name": slot_name,
                "identifier": SLOT_IDS[(intent_name, slot_name)],
                "description": None,
                "slotTypeName": slot["slotTypeName"],
                "obfuscationSetting": None,
                "valueElicitationSetting": {
                    "promptSpecification": {
                        "allowInterrupt": True,
                        "messageGroupsList": _montar_message_group(prompt_txt),
                        "maxRetries": max_retries,
                    },
                    "slotConstraint": elicitation.get("slotConstraint", "Required"),
                    "defaultValueSpecification": None,
                    "sampleUtterances": None,
                    "waitAndContinueSpecification": None,
                },
                "multipleValuesSetting": None,
            }
            arquivos_zip[f"{base_intent_dir}/Slots/{slot_name}/Slot.json"] = slot_json

    # Grava o pacote ZIP com timestamps fixos para builds determinísticos no Git
    with zipfile.ZipFile(OUTPUT_ZIP, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for rel_path, payload in sorted(arquivos_zip.items()):
            info = zipfile.ZipInfo(rel_path, date_time=(2026, 11, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            conteudo_bytes = json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")
            zf.writestr(info, conteudo_bytes)

    print(f"✅ Pacote de importação Lex V2 gerado com sucesso: {OUTPUT_ZIP.relative_to(ROOT_DIR)}")
    print(f"   Total de arquivos JSON no pacote: {len(arquivos_zip)}")
    return OUTPUT_ZIP


if __name__ == "__main__":
    gerar_zip()
