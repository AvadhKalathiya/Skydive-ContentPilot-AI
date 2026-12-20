"""Shared pytest fixtures for desktop tests (single Tcl/Tk root per session)."""

import tkinter as tk
import pytest


@pytest.fixture(scope="session", autouse=True)
def single_tk_root(monkeypatch_session=None):
    root = tk.Tk()
    root.withdraw()
    orig_init = None

    from desktop.floating_assistant import FloatingVoiceAssistant

    orig_init = FloatingVoiceAssistant.__init__

    def wrapped_init(self, *args, **kwargs):
        if "master" not in kwargs or kwargs["master"] is None:
            kwargs["master"] = root
        return orig_init(self, *args, **kwargs)

    FloatingVoiceAssistant.__init__ = wrapped_init  # type: ignore[method-assign]
    try:
        yield root
    finally:
        FloatingVoiceAssistant.__init__ = orig_init  # type: ignore[method-assign]
        try:
            root.destroy()
        except Exception:
            pass
