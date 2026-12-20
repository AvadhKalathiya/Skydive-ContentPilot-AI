import json
from typing import Literal
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.browser.browser_manager import BrowserManager, BrowserNavigationError
from app.core.config import Settings
from app.models.entities import DesignWorkflow, Task, WorkflowEvent, utc_now_iso

DEFAULT_SERVICE_URLS = {
    "canva": "https://www.canva.com/",
    "chatgpt": "https://chatgpt.com/",
}


class DesignWorkspaceCoordinator:
    """Coordinates Canva (user-assisted), ChatGPT (user-assisted), and Local HTML/CSS workspaces."""

    def __init__(self, db: Session, settings: Settings, browser_manager: BrowserManager) -> None:
        self.db = db
        self.settings = settings
        self.browser = browser_manager

    def _get_or_create_workflow(self, task_id: str, workflow_type: str) -> DesignWorkflow:
        wf = self.db.scalar(
            select(DesignWorkflow).where(
                DesignWorkflow.task_id == task_id,
                DesignWorkflow.workflow_type == workflow_type,
            )
        )
        if wf:
            return wf
        wf = DesignWorkflow(task_id=task_id, workflow_type=workflow_type, status="not_started")
        self.db.add(wf)
        self.db.flush()
        return wf

    async def open_external_workspace(
        self,
        task_id: str,
        workflow_type: Literal["canva", "chatgpt"],
        target_url: str | None = None,
        headless: bool | None = None,
    ) -> dict:
        task = self.db.get(Task, task_id)
        if not task:
            raise ValueError("Task not found")

        wf = self._get_or_create_workflow(task_id, workflow_type)
        url = target_url or DEFAULT_SERVICE_URLS[workflow_type]

        try:
            tab = await self.browser.open_tab(task_id, workflow_type, url, headless=headless)
        except BrowserNavigationError as exc:
            wf.status = "failed"
            wf.error_message = str(exc)
            wf.updated_at = utc_now_iso()
            self.db.commit()
            raise

        wf.browser_tab_id = tab.tab_id
        if tab.status == "error":
            wf.status = "failed"
            wf.error_message = tab.error_message
        elif wf.status not in ("completed", "asset_imported"):
            # Opening a tab NEVER marks a design complete; waits for user download & import
            wf.status = "waiting_for_user"
            wf.error_message = None

        wf.started_at = wf.started_at or utc_now_iso()
        wf.updated_at = utc_now_iso()

        self.db.add(
            WorkflowEvent(
                task_id=task_id,
                event_type="design.workflow.opened",
                status=wf.status,
                details_json=json.dumps({"workflow_type": workflow_type, "tab_id": tab.tab_id}),
            )
        )
        self.db.commit()
        return {"workflow_status": wf.status, "tab": tab.to_dict()}

    def skip_workflow(self, task_id: str, workflow_type: Literal["canva", "chatgpt", "html_css"]) -> dict:
        task = self.db.get(Task, task_id)
        if not task:
            raise ValueError("Task not found")
        wf = self._get_or_create_workflow(task_id, workflow_type)
        wf.status = "skipped"
        wf.updated_at = utc_now_iso()
        self.db.commit()
        return {"workflow_type": workflow_type, "status": wf.status}
