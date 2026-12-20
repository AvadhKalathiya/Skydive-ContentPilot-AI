from pathlib import Path
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_ENV: str = "development"
    APP_HOST: str = "127.0.0.1"
    APP_PORT: int = 8000
    FRONTEND_ORIGIN: str = "http://localhost:3000"

    DATABASE_URL: str = "sqlite:///./data/database/contentpilot.db"
    WORKSPACE_ROOT: str = "./data/workspaces"
    TEMP_ROOT: str = "./data/temp"
    BACKUP_ROOT: str = "./data/backups"

    LLM_PROVIDER: str = "ollama"
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "qwen2.5:1.5b"
    LLM_TEMPERATURE: float = 0.3
    LLM_TIMEOUT_SECONDS: int = 120

    STT_PROVIDER: str = "faster_whisper"
    STT_MODEL_SIZE: str = "small"
    STT_DEVICE: str = "cpu"
    STT_COMPUTE_TYPE: str = "int8"
    AUDIO_TEMP_RETENTION_MINUTES: int = 60

    MAX_UPLOAD_MB: int = 20

    PLAYWRIGHT_HEADLESS: bool = True
    BROWSER_PROFILE_DIR: str = "./data/browser_profiles/private_local_profile"
    BROWSER_NAV_TIMEOUT_MS: int = 20000

    ENABLE_COMFYUI: bool = False
    COMFYUI_BASE_URL: str = "http://127.0.0.1:8188"
    COMFYUI_MODEL: str = "v1-5-pruned-emaonly.safetensors"
    COMFYUI_TIMEOUT_SECONDS: int = 180

    ENABLE_CLOUD_LLM: bool = False
    ENABLE_PAID_SEARCH_API: bool = False
    ENABLE_PAID_IMAGE_API: bool = False
    ENABLE_CLOUD_STORAGE: bool = False

    @property
    def workspace_root_path(self) -> Path:
        return Path(self.WORKSPACE_ROOT).resolve()

    @property
    def temp_root_path(self) -> Path:
        return Path(self.TEMP_ROOT).resolve()

    @property
    def max_upload_bytes(self) -> int:
        return self.MAX_UPLOAD_MB * 1024 * 1024


@lru_cache
def get_settings() -> Settings:
    return Settings()
