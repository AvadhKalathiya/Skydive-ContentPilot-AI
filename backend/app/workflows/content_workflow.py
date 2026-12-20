from pathlib import Path
from typing import Callable

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt

from app.agents import (
    run_a01_voice,
    run_a02_intent,
    run_a03_research,
    run_a04_content,
    run_a05_design_prompts,
    run_a06_workflow_controller,
    run_a07_html_css,
    run_a08_quality_export,
)
from app.core.config import Settings
from app.schemas.agents import (
    DesignPromptsOutput,
    HtmlCssContentSchema,
    MasterContentBrief,
    ResearchOutput,
)
from app.schemas.api import BrandSettingsSchema, ContentTaskSpec
from app.workflows.workflow_state import ContentWorkflowState


def build_content_workflow(
    settings: Settings,
    checkpointer=None,
    rss_fetcher: Callable[[str, str], object] | None = None,
):
    """Build the single modular-monolith LangGraph workflow for agents A01-A08."""

    async def node_a01_voice(state: ContentWorkflowState) -> ContentWorkflowState:
        res = run_a01_voice(
            task_id=state["task_id"],
            settings=settings,
            command_text=state.get("command_text"),
        )
        results = list(state.get("agent_results", []))
        results.append(res.model_dump())
        if res.status == "failed":
            return {
                "agent_results": results,
                "errors": list(state.get("errors", [])) + res.errors,
                "current_stage": "voice_input",
                "overall_status": "failed",
            }
        return {
            "transcript": res.output.get("transcript", state.get("command_text", "")),
            "agent_results": results,
            "current_stage": "intent_extraction",
        }

    async def node_a02_intent(state: ContentWorkflowState) -> ContentWorkflowState:
        res = await run_a02_intent(
            task_id=state["task_id"],
            command_text=state.get("transcript") or state.get("command_text", ""),
            settings=settings,
        )
        results = list(state.get("agent_results", []))
        results.append(res.model_dump())
        return {
            "intent": res.output.get("specification", {}),
            "agent_results": results,
            "current_stage": "intent_confirmation",
            "overall_status": "waiting_for_user",
        }

    async def node_await_intent_approval(state: ContentWorkflowState) -> ContentWorkflowState:
        if state.get("intent_confirmed"):
            return {"intent_confirmed": True, "current_stage": "research"}
        decision = interrupt({"stage": "intent_confirmation", "intent": state.get("intent")})
        confirmed_intent = decision.get("specification") if isinstance(decision, dict) else None
        return {
            "intent": confirmed_intent or state.get("intent"),
            "intent_confirmed": True,
            "current_stage": "research",
            "overall_status": "running",
        }

    async def node_a03_research(state: ContentWorkflowState) -> ContentWorkflowState:
        spec = ContentTaskSpec.model_validate(state["intent"])
        res = await run_a03_research(
            task_id=state["task_id"],
            spec=spec,
            task_dir=Path(state["task_dir"]),
            settings=settings,
            rss_fetcher=rss_fetcher,
        )
        results = list(state.get("agent_results", []))
        results.append(res.model_dump())
        if res.status == "failed":
            return {
                "agent_results": results,
                "errors": list(state.get("errors", [])) + res.errors,
                "overall_status": "failed",
            }
        return {
            "research_results": res.output,
            "agent_results": results,
            "current_stage": "content_generation",
        }

    async def node_a04_content(state: ContentWorkflowState) -> ContentWorkflowState:
        spec = ContentTaskSpec.model_validate(state["intent"])
        research = ResearchOutput.model_validate(state["research_results"])
        res = await run_a04_content(
            task_id=state["task_id"],
            spec=spec,
            research=research,
            task_dir=Path(state["task_dir"]),
            settings=settings,
        )
        results = list(state.get("agent_results", []))
        results.append(res.model_dump())
        if res.status == "failed":
            return {
                "agent_results": results,
                "errors": list(state.get("errors", [])) + res.errors,
                "overall_status": "failed",
            }
        return {
            "master_content": res.output,
            "agent_results": results,
            "current_stage": "design_prompts",
        }

    async def node_a05_design_prompts(state: ContentWorkflowState) -> ContentWorkflowState:
        brief = MasterContentBrief.model_validate(state["master_content"])
        brand = BrandSettingsSchema.model_validate(state.get("brand_settings") or {})
        res = await run_a05_design_prompts(
            task_id=state["task_id"],
            brief=brief,
            brand=brand,
            task_dir=Path(state["task_dir"]),
            settings=settings,
        )
        results = list(state.get("agent_results", []))
        results.append(res.model_dump())
        if res.status == "failed":
            return {
                "agent_results": results,
                "errors": list(state.get("errors", [])) + res.errors,
                "overall_status": "failed",
            }
        return {
            "design_prompts": res.output,
            "agent_results": results,
            "current_stage": "content_approval",
            "overall_status": "waiting_for_user",
        }

    async def node_await_content_approval(state: ContentWorkflowState) -> ContentWorkflowState:
        if state.get("content_approved"):
            return {"content_approved": True, "current_stage": "design_workflows"}
        decision = interrupt(
            {
                "stage": "content_approval",
                "master_content": state.get("master_content"),
                "design_prompts": state.get("design_prompts"),
            }
        )
        updated_content = decision.get("master_content") if isinstance(decision, dict) else None
        return {
            "master_content": updated_content or state.get("master_content"),
            "content_approved": True,
            "current_stage": "design_workflows",
            "overall_status": "running",
        }

    async def node_a06_controller(state: ContentWorkflowState) -> ContentWorkflowState:
        res = run_a06_workflow_controller(
            task_id=state["task_id"],
            content_approved=bool(state.get("content_approved")),
            existing_statuses=state.get("design_workflow_status"),
        )
        results = list(state.get("agent_results", []))
        results.append(res.model_dump())
        return {
            "design_workflow_status": res.output.get("workflows", {}),
            "agent_results": results,
            "current_stage": "html_css_render",
        }

    async def node_a07_html_css(state: ContentWorkflowState) -> ContentWorkflowState:
        prompts = DesignPromptsOutput.model_validate(state["design_prompts"])
        brand = BrandSettingsSchema.model_validate(state.get("brand_settings") or {})
        dims = prompts.dimensions.get("html_css", [1080, 1080])
        res = await run_a07_html_css(
            task_id=state["task_id"],
            content=HtmlCssContentSchema.model_validate(prompts.html_css_content),
            brand=brand,
            task_dir=Path(state["task_dir"]),
            width=int(dims[0]),
            height=int(dims[1]),
        )
        results = list(state.get("agent_results", []))
        results.append(res.model_dump())
        wf = dict(state.get("design_workflow_status") or {})
        wf["html_css"] = {
            "workflow_type": "html_css",
            "status": "completed" if res.status == "completed" else "failed",
            "tab_opened": False,
        }
        return {
            "html_render_result": res.output,
            "design_workflow_status": wf,
            "agent_results": results,
            "current_stage": "quality_export",
        }

    async def node_a08_quality_export(state: ContentWorkflowState) -> ContentWorkflowState:
        res = run_a08_quality_export(
            task_id=state["task_id"],
            task_dir=Path(state["task_dir"]),
        )
        results = list(state.get("agent_results", []))
        results.append(res.model_dump())
        return {
            "quality_report": res.output,
            "agent_results": results,
            "current_stage": "final_output",
            "overall_status": res.output.get("overall_status", "partially_completed"),
        }

    def route_or_fail(next_node: str):
        def _router(state: ContentWorkflowState) -> str:
            return END if state.get("overall_status") == "failed" else next_node

        return _router

    graph = StateGraph(ContentWorkflowState)
    graph.add_node("a01_voice", node_a01_voice)
    graph.add_node("a02_intent", node_a02_intent)
    graph.add_node("await_intent_approval", node_await_intent_approval)
    graph.add_node("a03_research", node_a03_research)
    graph.add_node("a04_content", node_a04_content)
    graph.add_node("a05_design_prompts", node_a05_design_prompts)
    graph.add_node("await_content_approval", node_await_content_approval)
    graph.add_node("a06_controller", node_a06_controller)
    graph.add_node("a07_html_css", node_a07_html_css)
    graph.add_node("a08_quality_export", node_a08_quality_export)

    graph.add_edge(START, "a01_voice")
    graph.add_conditional_edges("a01_voice", route_or_fail("a02_intent"))
    graph.add_edge("a02_intent", "await_intent_approval")
    graph.add_edge("await_intent_approval", "a03_research")
    graph.add_conditional_edges("a03_research", route_or_fail("a04_content"))
    graph.add_conditional_edges("a04_content", route_or_fail("a05_design_prompts"))
    graph.add_conditional_edges("a05_design_prompts", route_or_fail("await_content_approval"))
    graph.add_edge("await_content_approval", "a06_controller")
    graph.add_edge("a06_controller", "a07_html_css")
    graph.add_edge("a07_html_css", "a08_quality_export")
    graph.add_edge("a08_quality_export", END)

    saver = checkpointer or MemorySaver()
    return graph.compile(checkpointer=saver)
