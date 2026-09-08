import os
from dataclasses import dataclass
@dataclass
class Settings:
    kafka_brokers: str = os.getenv("KAFKA_BROKERS","")
    database_url: str = os.getenv("DATABASE_URL","sqlite+aiosqlite:///./chronos.db")
    redis_url: str = os.getenv("REDIS_URL","")
    api_key: str = os.getenv("API_KEY","chronos-dev-key")
    jwt_secret: str = os.getenv("JWT_SECRET","change-me")
    llm_provider: str = os.getenv("LLM_PROVIDER","fallback")
    llm_api_key: str = os.getenv("LLM_API_KEY","")
    tenant_default: str = os.getenv("TENANT_DEFAULT","tenant-001")
settings = Settings()
