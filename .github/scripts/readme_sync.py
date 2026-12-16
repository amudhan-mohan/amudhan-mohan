"""Sync descriptive SVG aria-labels into README <img> alt attributes."""

from __future__ import annotations

from html import escape, unescape
from pathlib import Path
import re
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[2]
README_BY_LANG = {
    "ta": ROOT / "README.md",
    "en": ROOT / "README.en.md",
}


def extract_aria_label(svg_text: str) -> str | None:
    """Return the root <svg aria-label="..."> string if present."""
    try:
        root = ET.fromstring(svg_text)
        label = root.attrib.get("aria-label")
        if label:
            return " ".join(label.split())
    except ET.ParseError:
        pass
    match = re.search(r'<svg\b[^>]*\baria-label="([^"]+)"', svg_text)
    return " ".join(unescape(match.group(1)).split()) if match else None


def sync_img_alts(lang: str, svg_texts: dict[str, str]) -> None:
    """Update <img src="assets/{lang}/{name}" alt="..."> in the matching README."""
    readme_path = README_BY_LANG[lang]
    content = readme_path.read_text(encoding="utf-8")
    updated = content

    for filename, svg_text in svg_texts.items():
        label = extract_aria_label(svg_text)
        if not label:
            continue
        escaped = escape(label, quote=True)
        src_pat = re.escape(f"assets/{lang}/{filename}")
        img_re = re.compile(rf'(<img\b[^>]*\bsrc="{src_pat}"[^>]*?\balt=")[^"]*(")')
        updated = img_re.sub(lambda m: f"{m.group(1)}{escaped}{m.group(2)}", updated)

    if updated != content:
        readme_path.write_text(updated, encoding="utf-8")
