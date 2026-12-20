import hashlib
import html
from pathlib import Path
from typing import Literal

from PIL import Image, ImageStat

from app.core.paths import find_cached_chromium
from app.models.entities import utc_now_iso
from app.schemas.agents import AgentResult, HtmlCssContentSchema, HtmlCssRenderOutput
from app.schemas.api import BrandSettingsSchema

TemplateId = Literal["editorial_card", "stat_highlight", "minimal_quote"]
ImageFormat = Literal["png", "jpeg", "webp"]


def build_html_and_css(
    content: HtmlCssContentSchema,
    brand: BrandSettingsSchema,
    width: int,
    height: int,
    template_id: TemplateId = "editorial_card",
) -> tuple[str, str]:
    """Generate deterministic, XSS-safe HTML and CSS for the chosen template."""
    accent_bg = brand.primary_color if template_id == "stat_highlight" else "#FFFFFF"
    card_text = "#FFFFFF" if template_id == "stat_highlight" else brand.secondary_color
    sub_text = "#E2E8F0" if template_id == "stat_highlight" else "#475569"
    support_bg = "rgba(255,255,255,0.12)" if template_id == "stat_highlight" else "#F7F9FC"
    tag_bg = "rgba(255,255,255,0.2)" if template_id == "stat_highlight" else "#EFF6FF"
    tag_fg = "#FFFFFF" if template_id == "stat_highlight" else brand.primary_color
    title_size = "62px" if template_id == "minimal_quote" else "54px"

    css = f"""* {{ box-sizing: border-box; margin: 0; padding: 0; }}
body {{
  width: {width}px;
  height: {height}px;
  background: {brand.background_color};
  color: {card_text};
  font-family: {brand.font_family}, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 56px;
  overflow: hidden;
}}
.card {{
  width: 100%;
  height: 100%;
  border: 2px solid #E2E8F0;
  border-radius: 28px;
  background: {accent_bg};
  padding: 60px;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
}}
.tag {{
  display: inline-block;
  padding: 10px 20px;
  border-radius: 999px;
  background: {tag_bg};
  color: {tag_fg};
  font-size: 20px;
  font-weight: 700;
  letter-spacing: 0.04em;
  text-transform: uppercase;
}}
.title {{
  font-size: {title_size};
  line-height: 1.15;
  font-weight: 700;
  color: {card_text};
  margin-top: 28px;
}}
.subtitle {{
  font-size: 28px;
  line-height: 1.4;
  color: {sub_text};
  margin-top: 24px;
}}
.support {{
  font-size: 24px;
  line-height: 1.5;
  color: {card_text};
  background: {support_bg};
  border-left: 6px solid {tag_fg};
  padding: 24px 28px;
  border-radius: 12px;
  margin-top: 32px;
}}
.footer {{
  display: flex;
  justify-content: space-between;
  align-items: center;
  border-top: 1px solid rgba(148, 163, 184, 0.35);
  padding-top: 28px;
  font-size: 22px;
}}
.brand {{ font-weight: 700; color: {tag_fg}; }}
.cta {{ color: {sub_text}; font-weight: 500; }}
"""

    quote_prefix = "“" if template_id == "minimal_quote" else ""
    quote_suffix = "”" if template_id == "minimal_quote" else ""

    doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <title>{html.escape(content.title)}</title>
  <link rel="stylesheet" href="style.css" />
</head>
<body data-template="{template_id}">
  <main class="card">
    <div>
      <span class="tag">{html.escape(brand.brand_name)}</span>
      <h1 class="title">{quote_prefix}{html.escape(content.title)}{quote_suffix}</h1>
      <p class="subtitle">{html.escape(content.subtitle)}</p>
      <div class="support">{html.escape(content.supporting_text)}</div>
    </div>
    <footer class="footer">
      <span class="brand">{html.escape(brand.brand_name)}</span>
      <span class="cta">{html.escape(content.call_to_action)}</span>
    </footer>
  </main>
</body>
</html>
"""
    return doc, css


def generate_preview_thumbnail(source_path: Path, preview_path: Path, max_size: int = 360) -> Path:
    """Create a 360x360 PNG preview thumbnail using Pillow."""
    preview_path.parent.mkdir(parents=True, exist_ok=True)
    with Image.open(source_path) as img:
        thumb = img.convert("RGB")
        thumb.thumbnail((max_size, max_size))
        thumb.save(preview_path, format="PNG")
    return preview_path


async def run_a07_html_css(
    task_id: str,
    content: HtmlCssContentSchema,
    brand: BrandSettingsSchema,
    task_dir: Path,
    width: int = 1080,
    height: int = 1080,
    template_id: TemplateId = "editorial_card",
    output_format: ImageFormat = "png",
) -> AgentResult:
    """A07: Generate local HTML/CSS files, render screenshot via Playwright, validate & create preview."""
    started_at = utc_now_iso()
    design_dir = task_dir / "03_Designs" / "03_HTML_CSS"
    design_dir.mkdir(parents=True, exist_ok=True)

    html_path = design_dir / "design.html"
    css_path = design_dir / "style.css"
    raw_png_path = design_dir / "html_css_design.png"
    ext = "jpg" if output_format == "jpeg" else output_format
    final_img_path = design_dir / f"html_css_design.{ext}"
    preview_path = design_dir / "preview_thumb.png"

    html_doc, css_doc = build_html_and_css(content, brand, width, height, template_id=template_id)
    html_path.write_text(html_doc, encoding="utf-8")
    css_path.write_text(css_doc, encoding="utf-8")

    overflow_detected = False
    try:
        from playwright.async_api import async_playwright

        exe = find_cached_chromium()
        async with async_playwright() as p:
            launch_kwargs = {"headless": True}
            if exe:
                launch_kwargs["executable_path"] = exe
            browser = await p.chromium.launch(**launch_kwargs)
            try:
                page = await browser.new_page(viewport={"width": width, "height": height})
                await page.goto(html_path.resolve().as_uri(), wait_until="load")
                overflow_detected = await page.evaluate(
                    "() => document.documentElement.scrollHeight > document.documentElement.clientHeight"
                )
                await page.screenshot(path=str(raw_png_path), full_page=False)
            finally:
                await browser.close()

        if output_format != "png":
            with Image.open(raw_png_path) as im:
                im.convert("RGB").save(final_img_path, format=output_format.upper(), quality=92)
        else:
            final_img_path = raw_png_path

        with Image.open(final_img_path) as img:
            img.verify()
        with Image.open(final_img_path) as img:
            actual_w, actual_h = img.size
            stddev = sum(ImageStat.Stat(img.convert("RGB")).stddev) / 3.0

        if actual_w != width or actual_h != height:
            raise ValueError(f"Rendered dimensions {actual_w}x{actual_h} do not match {width}x{height}")
        if stddev < 1.0:
            raise ValueError("Rendered image appears blank (near-zero pixel variance).")

        generate_preview_thumbnail(final_img_path, preview_path)
        sha256 = hashlib.sha256(final_img_path.read_bytes()).hexdigest()

        out = HtmlCssRenderOutput(
            status="completed",
            html_path="03_Designs/03_HTML_CSS/design.html",
            css_path="03_Designs/03_HTML_CSS/style.css",
            png_path=f"03_Designs/03_HTML_CSS/{final_img_path.name}",
            width=actual_w,
            height=actual_h,
            overflow_detected=bool(overflow_detected),
        )
        out_dict = out.model_dump()
        out_dict["preview_path"] = "03_Designs/03_HTML_CSS/preview_thumb.png"
        out_dict["sha256"] = sha256
        out_dict["format"] = output_format.upper()
        out_dict["template_id"] = template_id

        warnings = ["Text overflow detected in rendered HTML/CSS layout."] if overflow_detected else []
        return AgentResult(
            task_id=task_id,
            agent_id="A07",
            status="completed",
            output=out_dict,
            warnings=warnings,
            started_at=started_at,
            completed_at=utc_now_iso(),
        )
    except Exception as exc:
        out = HtmlCssRenderOutput(
            status="failed",
            html_path="03_Designs/03_HTML_CSS/design.html",
            css_path="03_Designs/03_HTML_CSS/style.css",
            error_message=str(exc),
        )
        return AgentResult(
            task_id=task_id,
            agent_id="A07",
            status="failed",
            output=out.model_dump(),
            errors=[f"HTML/CSS rendering failed: {exc}"],
            started_at=started_at,
            completed_at=utc_now_iso(),
        )
