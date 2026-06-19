from __future__ import annotations
from datetime import datetime, timezone
import re
from typing import Any, Dict


def normalize_phone(value: Any) -> str | None:
    if not value:
        return None
    digits = re.sub(r"\D", "", str(value))
    if not digits:
        return None
    if len(digits) in (10, 11):
        digits = "55" + digits
    return digits


def first_present(payload: Dict[str, Any], paths: list[str]) -> Any:
    for path in paths:
        cur: Any = payload
        ok = True
        for part in path.split("."):
            if isinstance(cur, dict) and part in cur:
                cur = cur[part]
            else:
                ok = False
                break
        if ok and cur not in (None, ""):
            return cur
    return None


def parse_watidy_payload(payload: Dict[str, Any]) -> Dict[str, Any]:
    phone = first_present(payload, [
        "phone", "telefone", "number", "from", "contact.phone", "contact.number",
        "cliente.telefone", "data.phone", "data.from", "message.from"
    ])
    name = first_present(payload, [
        "name", "nome", "pushName", "contact.name", "cliente.nome", "data.name", "message.senderName"
    ])
    message = first_present(payload, [
        "message", "mensagem", "text", "body", "data.message", "data.text", "message.text", "message.body"
    ])
    tag = first_present(payload, ["tag", "etiqueta", "label", "data.tag", "data.label", "crm.tag"])
    crm_stage = first_present(payload, ["crm_stage", "etapa", "stage", "data.stage", "crm.stage", "crm.etapa"])
    event_datetime = first_present(payload, ["date", "data", "timestamp", "created_at", "data.created_at", "message.timestamp"])

    return {
        "phone": normalize_phone(phone),
        "customer_name": str(name).strip() if name else None,
        "message": str(message).strip() if message else None,
        "tag": str(tag).strip() if tag else None,
        "crm_stage": str(crm_stage).strip() if crm_stage else None,
        "event_datetime": str(event_datetime) if event_datetime else datetime.now(timezone.utc).isoformat(),
    }
