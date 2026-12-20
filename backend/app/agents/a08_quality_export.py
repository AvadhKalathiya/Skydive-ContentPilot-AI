import hashlib
import json
from pathlib import Path

from PIL import Image

from app.models.entities import utc_now_iso
from app.schemas.agents import AgentResult, QualityReportOutput

SUPPORTED_IMAGE_FORMATS = {"PNG", "JPEG", "WEBP"}


def validate_image_file(path: Path) -> tuple[bool, dict]:
    """Validate an image on disk using Pillow and compute its SHA-256 hash."""
    if not path.exists() or not path.is_file():
        return False, {"error": "File does not exist"}
    data = path.read_bytes()
    if not data:
        return False, {"error": "File is empty"}
    sha256 = hashlib.sha256(data).hexdigest()
    try:
        with Image.open(path) as img:
            img.verify()
        with Image.open(path) as img:
            fmt = (img.format or "").upper()
            w, h = img.size
        if fmt not in SUPPORTED_IMAGE_FORMATS:
            return False, {"error": f"Unsupported image format: {fmt}"}
        return True, {"format": fmt, "width": w, "height": h, "size_bytes": len(data), "sha256": sha256}
    except Exception as exc:
        return False, {"error": f"Corrupted or unreadable image: {exc}"}


def run_a08_quality_export(task_id: str, task_dir: Path) -> AgentResult:
    """A08: Validate all research, content, and design outputs and write 04_Final_Report/*.json."""
    started_at = utc_now_iso()
    exported_at = utc_now_iso()

    outputs: dict[str, str] = {}
    missing_assets: list[str] = []
    warnings: list[str] = []

    research_ok = (task_dir / "01_Research" / "research_report.md").exists() and (
        task_dir / "01_Research" / "sources.json"
    ).exists()
    outputs["research_report"] = "valid" if research_ok else "missing"
    if not research_ok:
        missing_assets.append("research_report")

    content_ok = (task_dir / "02_Content" / "master_content.md").exists() and (
        task_dir / "02_Content" / "design_prompts.md"
    ).exists()
    outputs["master_content"] = "valid" if content_ok else "missing"
    if not content_ok:
        missing_assets.append("master_content")

    # Design 1: Canva (user-assisted)
    canva_path = task_dir / "03_Designs" / "01_Canva" / "canva_design.png"
    canva_valid, canva_meta = validate_image_file(canva_path)
    if canva_path.exists():
        outputs["canva_design"] = "valid" if canva_valid else "invalid"
        if not canva_valid:
            warnings.append(f"Canva design invalid: {canva_meta.get('error')}")
            missing_assets.append("canva_design")
    else:
        outputs["canva_design"] = "missing"
        missing_assets.append("canva_design")

    # Design 2: ChatGPT (user-assisted)
    gpt_path = task_dir / "03_Designs" / "02_ChatGPT" / "chatgpt_generated_image.png"
    gpt_valid, gpt_meta = validate_image_file(gpt_path)
    if gpt_path.exists():
        outputs["chatgpt_image"] = "valid" if gpt_valid else "invalid"
        if not gpt_valid:
            warnings.append(f"ChatGPT image invalid: {gpt_meta.get('error')}")
            missing_assets.append("chatgpt_image")
    else:
        outputs["chatgpt_image"] = "missing"
        missing_assets.append("chatgpt_image")

    # Design 3: Local HTML/CSS
    html_png = task_dir / "03_Designs" / "03_HTML_CSS" / "html_css_design.png"
    html_src = task_dir / "03_Designs" / "03_HTML_CSS" / "design.html"
    css_src = task_dir / "03_Designs" / "03_HTML_CSS" / "style.css"
    html_valid, _ = validate_image_file(html_png)
    if html_valid and html_src.exists() and css_src.exists():
        outputs["html_css_design"] = "valid"
    else:
        outputs["html_css_design"] = "missing" if not html_png.exists() else "invalid"
        missing_assets.append("html_css_design")

    if not missing_assets:
        overall_status = "completed"
    elif outputs["html_css_design"] == "valid" and research_ok and content_ok:
        overall_status = "partially_completed"
    else:
        overall_status = "waiting_for_user"

    report = QualityReportOutput(
        task_id=task_id,
        overall_status=overall_status,  # type: ignore[arg-type]
        outputs=outputs,
        missing_assets=missing_assets,
        warnings=warnings,
        exported_at=exported_at,
    )

    report_dir = task_dir / "04_Final_Report"
    report_dir.mkdir(parents=True, exist_ok=True)
    (report_dir / "output_summary.json").write_text(
        json.dumps(
            {
                "task_id": task_id,
                "status": overall_status,
                "outputs": outputs,
                "missing_assets": missing_assets,
                "exported_at": exported_at,
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    (report_dir / "quality_report.json").write_text(report.model_dump_json(indent=2), encoding="utf-8")

    return AgentResult(
        task_id=task_id,
        agent_id="A08",
        status="completed" if overall_status == "completed" else "partially_completed",
        output=report.model_dump(),
        warnings=warnings,
        started_at=started_at,
        completed_at=utc_now_iso(),
    )
