from pathlib import Path
import logging
import os
import secrets
from pydantic_settings import BaseSettings, SettingsConfigDict

# Locate .env from root or local dir
ROOT_ENV = Path(__file__).resolve().parent.parent / ".env"
LOCAL_ENV = Path(__file__).resolve().parent / ".env"
ENV_FILE = str(ROOT_ENV if ROOT_ENV.exists() else LOCAL_ENV)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=ENV_FILE,
        env_file_encoding="utf-8",
        extra="ignore"
    )

    APP_NAME: str = "Kultura AI Inference Gateway"
    VERSION: str = "1.0.0"

    # Strict PostgreSQL Configuration
    POSTGRES_USER: str = os.getenv("POSTGRES_USER", "kultura")
    POSTGRES_PASSWORD: str = os.getenv("POSTGRES_PASSWORD", "kultura")
    POSTGRES_DB: str = os.getenv("POSTGRES_DB", "kultura")
    POSTGRES_HOST: str = os.getenv("POSTGRES_HOST", "db")
    POSTGRES_PORT: int = int(os.getenv("POSTGRES_PORT", "5432"))

    DATABASE_URL: str = os.getenv(
        "DATABASE_URL",
        f"postgresql+asyncpg://{os.getenv('POSTGRES_USER', 'kultura')}:{os.getenv('POSTGRES_PASSWORD', 'kultura')}@{os.getenv('POSTGRES_HOST', 'db')}:{os.getenv('POSTGRES_PORT', '5432')}/{os.getenv('POSTGRES_DB', 'kultura')}"
    )

    # Storage & Gateway Public URL
    MODELS_DIR: str = os.getenv("MODELS_DIR", "/models")
    DATA_UPLOAD_DIR: str = os.getenv("DATA_UPLOAD_DIR", "/data/uploads")
    PUBLIC_GATEWAY_URL: str | None = os.getenv("PUBLIC_GATEWAY_URL", None)

    # Docker Socket
    DOCKER_SOCKET: str = os.getenv("DOCKER_HOST", "unix:///var/run/docker.sock")
    # Host-side model directory as seen by the Docker daemon (needed when the gateway
    # itself runs inside a container and must bind-mount the host path, not its own).
    HOST_MODELS_DIR: str | None = os.getenv("HOST_MODELS_DIR", None)
    KOBOLDCPP_WORKSPACE_DIR: str | None = os.getenv("KOBOLDCPP_WORKSPACE_DIR", None)
    DATA_DIR: str = os.getenv("DATA_DIR", "/data")

    # Provider Endpoints
    OLLAMA_BASE_URL: str = os.getenv("OLLAMA_BASE_URL", "http://ollama:11434")
    LLAMACPP_BASE_URL: str = os.getenv("LLAMACPP_BASE_URL", "http://llamacpp:8080")
    KOBOLDCPP_BASE_URL: str = os.getenv("KOBOLDCPP_BASE_URL", "http://koboldcpp:5001")
    LMSTUDIO_BASE_URL: str = os.getenv("LMSTUDIO_BASE_URL", "http://host.docker.internal:1234")
    JAN_BASE_URL: str = os.getenv("JAN_BASE_URL", "http://host.docker.internal:1337")
    HOST_BRIDGE_URL: str = os.getenv("HOST_BRIDGE_URL", "http://host.docker.internal:8765")
    HOST_BRIDGE_TOKEN: str = os.getenv("HOST_BRIDGE_TOKEN", "")

    # Optional Capability Sidecars (Voice, RAG, MCP)
    WHISPER_BASE_URL: str = os.getenv("WHISPER_BASE_URL", "http://whisper:9000")
    KOKORO_BASE_URL: str = os.getenv("KOKORO_BASE_URL", "http://kokoro:8880")
    EMBEDDINGS_BASE_URL: str = os.getenv("EMBEDDINGS_BASE_URL", "http://embeddings:8000")
    DOCLING_BASE_URL: str = os.getenv("DOCLING_BASE_URL", "http://docling:5001")
    MCP_BASE_URL: str = os.getenv("MCP_BASE_URL", "http://mcp:3000")

    # Local fallback endpoints if not running in Docker
    LOCAL_OLLAMA_URL: str = os.getenv("LOCAL_OLLAMA_URL", "http://localhost:11434")
    LOCAL_LLAMACPP_URL: str = os.getenv("LOCAL_LLAMACPP_URL", "http://localhost:8080")
    LOCAL_KOBOLDCPP_URL: str = os.getenv("LOCAL_KOBOLDCPP_URL", "http://localhost:5001")
    LOCAL_LMSTUDIO_URL: str = os.getenv("LOCAL_LMSTUDIO_URL", "http://localhost:1234")
    LOCAL_JAN_URL: str = os.getenv("LOCAL_JAN_URL", "http://localhost:1337")
    LOCAL_WHISPER_URL: str = os.getenv("LOCAL_WHISPER_URL", "http://localhost:9000")
    LOCAL_KOKORO_URL: str = os.getenv("LOCAL_KOKORO_URL", "http://localhost:8880")
    LOCAL_EMBEDDINGS_URL: str = os.getenv("LOCAL_EMBEDDINGS_URL", "http://localhost:8001")
    LOCAL_DOCLING_URL: str = os.getenv("LOCAL_DOCLING_URL", "http://localhost:5002")
    LOCAL_MCP_URL: str = os.getenv("LOCAL_MCP_URL", "http://localhost:3001")

    # Orchestrator & VRAM
    AUTO_UNLOAD_MINUTES: int = int(os.getenv("AUTO_UNLOAD_MINUTES", "10"))
    GPU_TOTAL_VRAM_MB: int = int(os.getenv("GPU_TOTAL_VRAM_MB", "4096"))
    MAX_CONCURRENT_INFERENCE: int = int(os.getenv("MAX_CONCURRENT_INFERENCE", "1"))

    # Provider Pre-Flight & Docker Discovery
    PREFLIGHT_HEALTH_TIMEOUT_S: float = float(os.getenv("PREFLIGHT_HEALTH_TIMEOUT_S", "0.2"))
    COMPOSE_PROJECT_NAME: str | None = os.getenv("COMPOSE_PROJECT_NAME", None)
    DOCKER_LABEL_CACHE_TTL_S: float = float(os.getenv("DOCKER_LABEL_CACHE_TTL_S", "2.0"))

    # Phase 1: Joule Meter & Energy Economics
    TARIFF_PER_KWH: float = float(os.getenv("TARIFF_PER_KWH", "0.15"))
    CURRENCY: str = os.getenv("CURRENCY", "USD")
    GPU_AMORT_PER_HOUR: float = float(os.getenv("GPU_AMORT_PER_HOUR", "0.0"))
    IDLE_POWER_WATTS: float = float(os.getenv("IDLE_POWER_WATTS", "25.0"))
    IDLE_CALIBRATION_SEC: int = int(os.getenv("IDLE_CALIBRATION_SEC", "60"))
    POWER_SAMPLE_INTERVAL_SEC: float = float(os.getenv("POWER_SAMPLE_INTERVAL_SEC", "0.1"))

    # Phase 2: Economics & Per-Key Budgets
    CLOUD_REFERENCE_MODEL: str = os.getenv("CLOUD_REFERENCE_MODEL", "GPT-4o / Claude 3.5 Sonnet")
    CLOUD_PRICE_PER_1M_TOKENS: float = float(os.getenv("CLOUD_PRICE_PER_1M_TOKENS", "5.00"))
    GPU_CAPEX_USD: float = float(os.getenv("GPU_CAPEX_USD", "1500.0"))
    GPU_LIFETIME_HOURS: float = float(os.getenv("GPU_LIFETIME_HOURS", "17520.0"))
    DEFAULT_KEY_MONTHLY_BUDGET_USD: float = float(os.getenv("DEFAULT_KEY_MONTHLY_BUDGET_USD", "0.0"))

    # RAG Retrieval
    RAG_TOP_K: int = int(os.getenv("RAG_TOP_K", "5"))

    # Web Search Providers
    SEARXNG_URL: str | None = os.getenv("SEARXNG_URL", None)
    TAVILY_API_KEY: str | None = os.getenv("TAVILY_API_KEY", None)
    BRAVE_API_KEY: str | None = os.getenv("BRAVE_API_KEY", None)

    # Admin & Authentication Credentials
    ENVIRONMENT: str = os.getenv("ENVIRONMENT", os.getenv("KULTURA_ENV", "development"))
    KULTURA_OFFLINE: bool = os.getenv("KULTURA_OFFLINE", "false").lower() in ("true", "1", "yes")
    INSECURE_PASSWORDS: set[str] = {"ucantrustme", "admin", "password", "12345678", "admin123", "kultura", "root"}

    ADMIN_ID: str = os.getenv("ADMIN_ID", "admin@example.com")
    ADMIN_PASS: str = os.getenv("ADMIN_PASS", "")
    JWT_SECRET_KEY: str = os.getenv("JWT_SECRET_KEY", "")
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 days

    # CORS: comma-separated list of allowed origins. Defaults to the local dev frontend only;
    # override with the deployment's real origin(s) rather than widening to "*" with credentials.
    # Kept as a plain str field (not list[str]): pydantic-settings tries to JSON-decode env
    # values for list-typed fields, which would reject an ordinary comma-separated string.
    CORS_ORIGINS: str = os.getenv("CORS_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000")

    @property
    def CORS_ORIGINS_LIST(self) -> list[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]

    # Contributor zero-GPU/zero-engine mode: registers an in-process simulated provider
    # ("mock") alongside the 5 real engines. Off by default; has no effect on normal use.
    ENABLE_MOCK_PROVIDER: bool = os.getenv("ENABLE_MOCK_PROVIDER", "false").lower() in ("true", "1", "yes")


# Known-insecure placeholder values that must never be used as a real JWT secret.
_INSECURE_JWT_SECRETS = {
    "",
    "kultura-super-secure-jwt-secret-key-32chars-min-change-in-prod",
    "change-this-to-a-secure-random-32-character-secret-key-in-prod",
}


def _resolve_jwt_secret(environment: str, raw_secret: str) -> str:
    """
    Fail fast on a missing or known-insecure JWT_SECRET_KEY outside development,
    mirroring the admin password policy in database.py. In development, generate an
    ephemeral per-process secret instead of running on a value visible in this public
    repository (existing sessions will not survive a restart until JWT_SECRET_KEY is set).
    """
    is_prod = environment.lower() in ("production", "prod")
    if raw_secret not in _INSECURE_JWT_SECRETS and len(raw_secret) >= 32:
        return raw_secret

    if is_prod:
        raise RuntimeError(
            "Refusing to start in production mode with a missing or insecure JWT_SECRET_KEY! "
            "Set a random value of at least 32 characters, e.g. via `openssl rand -hex 32`."
        )

    generated = secrets.token_urlsafe(32)
    logging.getLogger("kultura.config").warning(
        "No secure JWT_SECRET_KEY set outside production; generated an ephemeral key for this "
        "process only. Sessions will not survive a restart. Set JWT_SECRET_KEY in .env to persist them."
    )
    return generated


settings = Settings()
settings.JWT_SECRET_KEY = _resolve_jwt_secret(settings.ENVIRONMENT, settings.JWT_SECRET_KEY)

