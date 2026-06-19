from functools import lru_cache
from pydantic import BaseModel
from dotenv import load_dotenv
import os

load_dotenv()

class Settings(BaseModel):
    watidy_webhook_secret: str = os.getenv("WATIDY_WEBHOOK_SECRET", "")
    gestaoclick_api_url: str = os.getenv("GESTAOCLICK_API_URL", "https://api.gestaoclick.com")
    gestaoclick_api_key: str = os.getenv("GESTAOCLICK_API_KEY", "")
    gestaoclick_access_token: str = os.getenv("GESTAOCLICK_ACCESS_TOKEN", "")
    database_path: str = os.getenv("DATABASE_PATH", "data/watidy_crm.sqlite3")
    crm_inteligente_webhook_url: str = os.getenv("CRM_INTELIGENTE_WEBHOOK_URL", "")
    seller_alert_mode: str = os.getenv("SELLER_ALERT_MODE", "local")

@lru_cache
def get_settings() -> Settings:
    return Settings()
