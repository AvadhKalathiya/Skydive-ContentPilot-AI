from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal
from urllib.parse import urlparse
from uuid import uuid4

from playwright.async_api import BrowserContext, Page, Playwright, async_playwright

from app.core.config import Settings
from app.core.paths import find_cached_chromium
from app.models.entities import utc_now_iso

TabType = Literal["canva", "chatgpt", "local_preview"]
TabStatus = Literal["not_started", "opening", "opened", "waiting_for_user", "closed", "error"]

APPROVED_HOSTS = {"www.canva.com", "canva.com", "chatgpt.com", "chat.openai.com", "127.0.0.1", "localhost"}


@dataclass
class TabRecord:
    tab_id: str
    task_id: str
    tab_type: TabType
    page_url: str
    status: TabStatus
    error_message: str | None = None
    created_at: str = field(default_factory=utc_now_iso)
    last_updated_at: str = field(default_factory=utc_now_iso)

    def to_dict(self) -> dict:
        return {
            "tab_id": self.tab_id,
            "task_id": self.task_id,
            "tab_type": self.tab_type,
            "page_url": self.page_url,
            "status": self.status,
            "error_message": self.error_message,
            "created_at": self.created_at,
            "last_updated_at": self.last_updated_at,
        }


class BrowserNavigationError(ValueError):
    """Raised when navigation target is disallowed or fails."""


class BrowserManager:
    """Manages an isolated Playwright persistent browser context and task-scoped tab registry."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self._playwright: Playwright | None = None
        self._context: BrowserContext | None = None
        self._pages: dict[tuple[str, str], Page] = {}
        self._registry: dict[tuple[str, str], TabRecord] = {}

    @property
    def profile_dir(self) -> Path:
        return Path(self.settings.BROWSER_PROFILE_DIR).resolve()

    @property
    def is_running(self) -> bool:
        return self._context is not None

    def _validate_url(self, url: str) -> None:
        parsed = urlparse(url)
        if parsed.scheme == "file":
            return
        if parsed.scheme not in ("http", "https"):
            raise BrowserNavigationError(f"Unsupported URL scheme: {parsed.scheme}")
        host = (parsed.hostname or "").lower()
        if host not in APPROVED_HOSTS:
            raise BrowserNavigationError(
                f"Destination host '{host}' is not in the approved browser destinations."
            )

    async def start_session(self, headless: bool | None = None) -> dict:
        if self._context is not None:
            return {"status": "running", "profile_dir": str(self.profile_dir), "reused": True}

        self.profile_dir.mkdir(parents=True, exist_ok=True)
        self._playwright = await async_playwright().start()
        exe = find_cached_chromium()
        launch_kwargs: dict = {
            "user_data_dir": str(self.profile_dir),
            "headless": self.settings.PLAYWRIGHT_HEADLESS if headless is None else headless,
            "accept_downloads": True,
        }
        if exe:
            launch_kwargs["executable_path"] = exe

        self._context = await self._playwright.chromium.launch_persistent_context(**launch_kwargs)
        return {"status": "running", "profile_dir": str(self.profile_dir), "reused": False}

    async def open_tab(
        self,
        task_id: str,
        tab_type: TabType,
        url: str,
        headless: bool | None = None,
    ) -> TabRecord:
        self._validate_url(url)
        if self._context is None:
            await self.start_session(headless=headless)

        key = (task_id, tab_type)
        existing_page = self._pages.get(key)
        existing_rec = self._registry.get(key)

        # Prevent duplicate tabs on retries if page is still open
        if existing_page is not None and not existing_page.is_closed() and existing_rec is not None:
            existing_rec.last_updated_at = utc_now_iso()
            return existing_rec

        rec = TabRecord(
            tab_id=f"tab_{uuid4().hex[:10]}",
            task_id=task_id,
            tab_type=tab_type,
            page_url=url,
            status="opening",
        )
        self._registry[key] = rec

        assert self._context is not None
        page = await self._context.new_page()
        self._pages[key] = page

        def _on_close() -> None:
            rec.status = "closed"
            rec.last_updated_at = utc_now_iso()

        page.on("close", lambda _p: _on_close())

        try:
            await page.goto(url, timeout=self.settings.BROWSER_NAV_TIMEOUT_MS, wait_until="domcontentloaded")
            rec.status = "waiting_for_user" if tab_type in ("canva", "chatgpt") else "opened"
            rec.last_updated_at = utc_now_iso()
        except Exception as exc:
            rec.status = "error"
            rec.error_message = str(exc)
            rec.last_updated_at = utc_now_iso()

        return rec

    def get_tabs(self, task_id: str) -> list[dict]:
        return [
            rec.to_dict()
            for (tid, _), rec in self._registry.items()
            if tid == task_id
        ]

    async def stop_session(self) -> dict:
        for rec in self._registry.values():
            if rec.status in ("opened", "waiting_for_user", "opening"):
                rec.status = "closed"
                rec.last_updated_at = utc_now_iso()
        self._pages.clear()

        if self._context is not None:
            try:
                await self._context.close()
            finally:
                self._context = None
        if self._playwright is not None:
            try:
                await self._playwright.stop()
            finally:
                self._playwright = None
        return {"status": "stopped"}
