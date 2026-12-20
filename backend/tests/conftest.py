from pathlib import Path
import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings, get_settings
from app.core.database import Base, create_app_engine
from app.main import create_app


@pytest.fixture()
def test_settings(tmp_path: Path) -> Settings:
    db_file = tmp_path / "test_contentpilot.db"
    return Settings(
        APP_ENV="test",
        DATABASE_URL=f"sqlite:///{db_file.as_posix()}",
        WORKSPACE_ROOT=str(tmp_path / "workspaces"),
        TEMP_ROOT=str(tmp_path / "temp"),
        BACKUP_ROOT=str(tmp_path / "backups"),
        LLM_PROVIDER="mock",
        STT_PROVIDER="mock",
        ENABLE_CLOUD_LLM=False,
        ENABLE_PAID_SEARCH_API=False,
        ENABLE_PAID_IMAGE_API=False,
        ENABLE_CLOUD_STORAGE=False,
    )


@pytest.fixture()
def client(test_settings: Settings):
    from sqlalchemy.orm import sessionmaker
    from app.core.database import get_db

    engine = create_app_engine(test_settings.DATABASE_URL)
    TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)
    Base.metadata.create_all(bind=engine)

    app = create_app()
    app.dependency_overrides[get_settings] = lambda: test_settings

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    Base.metadata.drop_all(bind=engine)
    engine.dispose()
