from pathlib import Path

from app.core.config import Settings
from app.models.entities import utc_now_iso
from app.schemas.agents import (
    AgentResult,
    CanvaDesignBriefSchema,
    DesignPromptsOutput,
    HtmlCssContentSchema,
    MasterContentBrief,
)
from app.schemas.api import BrandSettingsSchema
from app.services.llm_service import OllamaClient, OllamaOutputValidationError, OllamaUnavailableError


async def run_a05_design_prompts(
    task_id: str,
    brief: MasterContentBrief,
    brand: BrandSettingsSchema,
    task_dir: Path,
    settings: Settings,
) -> AgentResult:
    """A05: Generate aligned Canva brief, ChatGPT image prompt, and HTML/CSS copy."""
    started_at = utc_now_iso()
    dims = [1200, 1200] if brand.default_dimensions == "1200x1200" else [1080, 1080]

    if settings.LLM_PROVIDER == "mock":
        prompts = DesignPromptsOutput(
            visual_direction=f"Clean light editorial style using {brand.primary_color} and {brand.secondary_color}",
            canva_design_brief=CanvaDesignBriefSchema(
                headline=brief.headline,
                layout="Top category tag, bold headline, 3 concise bullet points, bottom brand footer",
                colors=[brand.primary_color, brand.secondary_color, brand.background_color],
                instructions=(
                    f"Select a clean square ({dims[0]}x{dims[1]}) tech editorial template in Canva. "
                    f"Use headline '{brief.headline}' and key points from the Master Content Brief."
                ),
            ),
            chatgpt_image_prompt=(
                f"Create a clean, modern {dims[0]}x{dims[1]} square editorial graphic illustrating '{brief.selected_topic}'. "
                f"Minimalist light background ({brand.background_color}), accents in {brand.primary_color} and {brand.secondary_color}, "
                "crisp vector-style composition, no cluttered text."
            ),
            html_css_content=HtmlCssContentSchema(
                title=brief.headline[:90],
                subtitle=brief.hook[:140],
                supporting_text=brief.key_points[0][:160] if brief.key_points else brief.selected_topic,
                call_to_action=brief.call_to_action[:80],
            ),
            dimensions={"canva": dims, "chatgpt": dims, "html_css": dims},
        )
    else:
        client = OllamaClient(settings)
        system_prompt = (
            "You are A05 Design Prompt Agent. Return strict JSON matching DesignPromptsOutput: "
            "visual_direction (string), canva_design_brief {headline, layout, colors, instructions}, "
            "chatgpt_image_prompt (string), html_css_content {title, subtitle, supporting_text, call_to_action}, "
            "dimensions {canva:[w,h], chatgpt:[w,h], html_css:[w,h]}. Keep text concise and consistent."
        )
        prompt = (
            f"Approved Topic: {brief.selected_topic}\nHeadline: {brief.headline}\n"
            f"Hook: {brief.hook}\nKey Points: {brief.key_points}\nCTA: {brief.call_to_action}\n"
            f"Brand: {brand.brand_name}, Primary={brand.primary_color}, Secondary={brand.secondary_color}, "
            f"Background={brand.background_color}, Dimensions={dims}"
        )
        try:
            prompts = await client.generate_structured(prompt, DesignPromptsOutput, system_prompt)
        except (OllamaUnavailableError, OllamaOutputValidationError) as exc:
            return AgentResult(
                task_id=task_id,
                agent_id="A05",
                status="failed",
                errors=[str(exc)],
                started_at=started_at,
                completed_at=utc_now_iso(),
            )

    content_dir = task_dir / "02_Content"
    content_dir.mkdir(parents=True, exist_ok=True)
    md = "\n".join(
        [
            f"# Design Prompts: {brief.selected_topic}",
            f"**Visual Direction:** {prompts.visual_direction}",
            "",
            "## 1. Canva Design Brief",
            f"- **Headline:** {prompts.canva_design_brief.headline}",
            f"- **Layout:** {prompts.canva_design_brief.layout}",
            f"- **Colors:** {', '.join(prompts.canva_design_brief.colors)}",
            f"- **Instructions:** {prompts.canva_design_brief.instructions}",
            "",
            "## 2. ChatGPT Image Prompt",
            prompts.chatgpt_image_prompt,
            "",
            "## 3. HTML/CSS Structured Copy",
            f"- **Title:** {prompts.html_css_content.title}",
            f"- **Subtitle:** {prompts.html_css_content.subtitle}",
            f"- **Supporting Text:** {prompts.html_css_content.supporting_text}",
            f"- **CTA:** {prompts.html_css_content.call_to_action}",
        ]
    )
    (content_dir / "design_prompts.md").write_text(md, encoding="utf-8")

    return AgentResult(
        task_id=task_id,
        agent_id="A05",
        status="completed",
        output=prompts.model_dump(),
        started_at=started_at,
        completed_at=utc_now_iso(),
    )
