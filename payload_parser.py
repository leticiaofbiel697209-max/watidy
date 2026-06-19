from __future__ import annotations
import requests
from typing import Optional, Dict, Any
from .config import get_settings


def _headers() -> dict[str, str]:
    settings = get_settings()
    headers = {"Accept": "application/json", "Content-Type": "application/json"}
    if settings.gestaoclick_api_key:
        headers["access-token"] = settings.gestaoclick_api_key
    if settings.gestaoclick_access_token:
        headers["Authorization"] = f"Bearer {settings.gestaoclick_access_token}"
    return headers


def find_customer(phone: str | None, name: str | None = None) -> Optional[Dict[str, Any]]:
    """Tenta localizar cliente no GestãoClick. Ajuste os endpoints conforme sua conta/API."""
    settings = get_settings()
    if not settings.gestaoclick_api_url or not (phone or name):
        return None

    base_url = settings.gestaoclick_api_url.rstrip("/")
    queries = []
    if phone:
        queries.append(phone)
    if name:
        queries.append(name)

    for q in queries:
        try:
            resp = requests.get(
                f"{base_url}/clientes",
                headers=_headers(),
                params={"pesquisa": q},
                timeout=12,
            )
            resp.raise_for_status()
            data = resp.json()
            items = data.get("data") if isinstance(data, dict) else data
            if isinstance(items, list) and items:
                customer = items[0]
                return {
                    "id": str(customer.get("id") or customer.get("codigo") or ""),
                    "name": customer.get("nome") or customer.get("razao_social") or name,
                    "raw": customer,
                }
        except Exception:
            continue
    return None


def find_seller_for_customer(customer: Optional[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    if not customer:
        return None
    raw = customer.get("raw") or {}
    seller = raw.get("vendedor") or raw.get("vendedor_responsavel") or {}
    if isinstance(seller, dict) and seller:
        return {"id": str(seller.get("id") or ""), "name": seller.get("nome") or "Vendedor"}
    seller_name = raw.get("nome_vendedor") or raw.get("vendedor_nome")
    seller_id = raw.get("vendedor_id")
    if seller_name or seller_id:
        return {"id": str(seller_id or ""), "name": seller_name or "Vendedor"}
    return None
