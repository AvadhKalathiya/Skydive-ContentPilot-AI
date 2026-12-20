from pathlib import Path

from app.core.config import Settings
from app.models.entities import utc_now_iso
from app.schemas.agents import AgentResult, MasterContentBrief, ResearchOutput
from app.schemas.api import ContentTaskSpec
from app.services.llm_service import OllamaClient, OllamaOutputValidationError, OllamaUnavailableError


async def run_a04_content(
    task_id: str,
    spec: ContentTaskSpec,
    research: ResearchOutput,
    task_dir: Path,
    settings: Settings,
) -> AgentResult:
    """A04: Synthesize research into a MasterContentBrief separating verified facts from AI interpretation."""
    started_at = utc_now_iso()
    source_ids = [s.source_id for s in research.sources]

    if settings.LLM_PROVIDER == "mock":
        verified_facts = [
            f"[{f.source_id}] {f.finding_text}" for f in research.findings[:3]
        ] or ["No external sources were retrieved; content reflects user-provided topic only."]
        brief = MasterContentBrief(
            selected_topic=research.recommended_topic,
            audience=spec.audience,
            headline=f"How {research.recommended_topic} Is Reshaping {spec.niche}",
            hook=f"Teams in {spec.region} are moving from prototypes to reliable, human-approved workflows.",
            verified_facts=verified_facts,
            ai_interpretation=[
                f"Interpretation: Adopting structured schemas and local-first tooling lowers operational risk in {spec.niche}."
            ],
            key_points=[
                "Stateful orchestration with explicit human approval checkpoints",
                "Source-backed research without fabricated metrics",
                "Local-first execution with deterministic validation",
            ],
            linkedin_post=(
                f"How {research.recommended_topic} Is Reshaping {spec.niche}\n\n"
                f"Across {spec.region}, engineering teams are prioritizing reliability:\n"
                + "\n".join(f"• {fact}" for fact in verified_facts)
                + "\n\nWhat workflow bottlenecks are you solving next?\n\n#AIEngineering #Automation"
            ),
            instagram_caption=(
                f"{research.recommended_topic} in {spec.region}: Reliability over hype.\n"
                f"{verified_facts[0]}\n\n#AIAgents #TechTrends #ContentPilot"
            ),
            hashtags=["#AIEngineering", "#AIAgents", "#LocalFirst", "#Automation"],
            call_to_action="Share which workflow you are automating this week.",
            source_ids=source_ids,
        )
    else:
        client = OllamaClient(settings)
        sources_context = "\n".join(
            f"- [{s.source_id}] {s.title}: {s.summary} (URL: {s.url})" for s in research.sources
        )
        system_prompt = (
            "You are A04 Analysis & Content Generation Agent. Return strict JSON matching MasterContentBrief. "
            "Keys: selected_topic, audience, headline, hook, verified_facts (list of strings citing [source_id]), "
            "ai_interpretation (list of strings clearly labeled as interpretation), key_points (list), "
            "linkedin_post (string), instagram_caption (string), hashtags (list), call_to_action (string), "
            "source_ids (list of valid source_ids). Never fabricate statistics."
        )
        prompt = (
            f"Topic: {research.recommended_topic}\nNiche: {spec.niche}\nRegion: {spec.region}\n"
            f"Audience: {spec.audience}\nTone: {spec.tone}\nLanguage: {spec.language}\n"
            f"Verified Research Sources:\n{sources_context or 'None retrieved.'}"
        )
        try:
            brief = await client.generate_structured(prompt, MasterContentBrief, system_prompt)
            # Ensure source_ids only reference actual retrieved sources
            valid_set = set(source_ids)
            brief.source_ids = [sid for sid in brief.source_ids if sid in valid_set] or source_ids
        except (OllamaUnavailableError, OllamaOutputValidationError) as exc:
            return AgentResult(
                task_id=task_id,
                agent_id="A04",
                status="failed",
                errors=[str(exc)],
                started_at=started_at,
                completed_at=utc_now_iso(),
            )

    content_dir = task_dir / "02_Content"
    content_dir.mkdir(parents=True, exist_ok=True)
    (content_dir / "linkedin_post.md").write_text(brief.linkedin_post, encoding="utf-8")
    (content_dir / "instagram_caption.md").write_text(brief.instagram_caption, encoding="utf-8")
    (content_dir / "hashtags.txt").write_text("\n".join(brief.hashtags), encoding="utf-8")

    master_md = "\n".join(
        [
            f"# Master Content Brief: {brief.selected_topic}",
            f"**Headline:** {brief.headline}",
            f"**Hook:** {brief.hook}",
            "",
            "## Verified Facts (Source-Backed)",
            *[f"- {f}" for f in brief.verified_facts],
            "",
            "## AI-Generated Interpretation",
            *[f"- {i}" for i in brief.ai_interpretation],
            "",
            f"## Call to Action\n{brief.call_to_action}",
        ]
    )
    (content_dir / "master_content.md").write_text(master_md, encoding="utf-8")

    return AgentResult(
        task_id=task_id,
        agent_id="A04",
        status="waiting_for_user",
        output=brief.model_dump(),
        started_at=started_at,
        completed_at=utc_now_iso(),
    )
