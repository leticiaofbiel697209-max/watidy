from __future__ import annotations
from datetime import datetime, timezone
import json
import requests
from typing import Dict, Any
from .database import execute, query
from .payload_parser import parse_watidy_payload
from .gestaoclick import find_customer, find_seller_for_customer
from .config import get_settings


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def save_event(parsed: Dict[str, Any], payload: Dict[str, Any]) -> int:
    return execute(
        """
        INSERT INTO watidy_events
        (received_at, event_datetime, phone, customer_name, message, tag, crm_stage, raw_payload, status)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        [
            now_iso(), parsed.get("event_datetime"), parsed.get("phone"), parsed.get("customer_name"),
            parsed.get("message"), parsed.get("tag"), parsed.get("crm_stage"), json.dumps(payload, ensure_ascii=False), "received"
        ],
    )


def update_event(event_id: int, **fields: Any) -> None:
    if not fields:
        return
    cols = ", ".join([f"{k} = ?" for k in fields])
    execute(f"UPDATE watidy_events SET {cols} WHERE id = ?", [*fields.values(), event_id])


def register_history(event_id: int, parsed: Dict[str, Any], customer: Dict[str, Any] | None, seller: Dict[str, Any] | None) -> None:
    execute(
        """
        INSERT INTO customer_history
        (event_id, customer_id, phone, customer_name, message, seller_id, seller_name, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        [
            event_id,
            customer.get("id") if customer else None,
            parsed.get("phone"),
            (customer.get("name") if customer else parsed.get("customer_name")),
            parsed.get("message"),
            seller.get("id") if seller else None,
            seller.get("name") if seller else None,
            now_iso(),
        ],
    )


def create_seller_alert(event_id: int, parsed: Dict[str, Any], seller: Dict[str, Any] | None, customer: Dict[str, Any] | None) -> None:
    execute(
        """
        INSERT INTO seller_alerts
        (event_id, seller_id, seller_name, phone, customer_name, message, status, created_at)
        VALUES (?, ?, ?, ?, ?, ?, 'pending', ?)
        """,
        [
            event_id,
            seller.get("id") if seller else None,
            seller.get("name") if seller else "SEM VENDEDOR",
            parsed.get("phone"),
            customer.get("name") if customer else parsed.get("customer_name"),
            parsed.get("message"),
            now_iso(),
        ],
    )


def notify_crm_inteligente(event_id: int) -> None:
    settings = get_settings()
    if not settings.crm_inteligente_webhook_url:
        return
    event = query("SELECT * FROM watidy_events WHERE id = ?", [event_id])
    if not event:
        return
    requests.post(settings.crm_inteligente_webhook_url, json=event[0], timeout=8)


def process_payload(payload: Dict[str, Any]) -> int:
    parsed = parse_watidy_payload(payload)
    event_id = save_event(parsed, payload)

    try:
        customer = find_customer(parsed.get("phone"), parsed.get("customer_name"))
        seller = find_seller_for_customer(customer)
        register_history(event_id, parsed, customer, seller)
        create_seller_alert(event_id, parsed, seller, customer)
        update_event(
            event_id,
            customer_id=customer.get("id") if customer else None,
            customer_name=customer.get("name") if customer else parsed.get("customer_name"),
            seller_id=seller.get("id") if seller else None,
            seller_name=seller.get("name") if seller else None,
            status="processed" if customer else "pending_customer_match",
            error=None,
        )
        try:
            notify_crm_inteligente(event_id)
        except Exception as exc:
            update_event(event_id, status="processed_crm_notify_failed", error=str(exc))
    except Exception as exc:
        update_event(event_id, status="pending_reprocess", error=str(exc))
    return event_id


def reprocess_pending(limit: int = 50) -> int:
    rows = query(
        "SELECT id, raw_payload FROM watidy_events WHERE status IN ('pending_reprocess','pending_customer_match','received') ORDER BY id ASC LIMIT ?",
        [limit],
    )
    total = 0
    for row in rows:
        try:
            process_payload(json.loads(row["raw_payload"]))
            update_event(row["id"], status="reprocessed")
            total += 1
        except Exception as exc:
            update_event(row["id"], status="pending_reprocess", error=str(exc))
    return total
