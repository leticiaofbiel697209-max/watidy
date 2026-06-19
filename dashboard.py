from fastapi import FastAPI, Request, Header, HTTPException, Query
from fastapi.responses import JSONResponse
from .config import get_settings
from .database import init_db
from .processor import process_payload, reprocess_pending

app = FastAPI(title="Webhook waTidy - CRM Inteligente Novaprint")

@app.on_event("startup")
def startup() -> None:
    init_db()


def validate_secret(x_watidy_secret: str | None, token: str | None) -> None:
    expected = get_settings().watidy_webhook_secret
    if expected and x_watidy_secret != expected and token != expected:
        raise HTTPException(status_code=401, detail="Token inválido")

@app.get("/health")
def health() -> dict:
    return {"status": "ok"}

@app.post("/webhook/watidy")
async def watidy_webhook(
    request: Request,
    x_watidy_secret: str | None = Header(default=None),
    token: str | None = Query(default=None),
):
    validate_secret(x_watidy_secret, token)
    payload = await request.json()
    event_id = process_payload(payload)
    return JSONResponse({"ok": True, "event_id": event_id})

@app.post("/admin/reprocess")
def admin_reprocess(
    x_watidy_secret: str | None = Header(default=None),
    token: str | None = Query(default=None),
):
    validate_secret(x_watidy_secret, token)
    total = reprocess_pending()
    return {"ok": True, "reprocessed": total}
