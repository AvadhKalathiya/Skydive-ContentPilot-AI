from app.browser.browser_manager import BrowserManager

_browser_manager: BrowserManager | None = None


def get_browser_manager(settings) -> BrowserManager:
    global _browser_manager
    if _browser_manager is None:
        _browser_manager = BrowserManager(settings)
    return _browser_manager
