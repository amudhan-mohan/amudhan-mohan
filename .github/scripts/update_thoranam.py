"""Generate Tamil & English Thoranam skill banner SVGs from .github/profile-config.json."""

from __future__ import annotations

from html import escape
import json
from pathlib import Path
import random

from readme_sync import sync_img_alts

ROOT = Path(__file__).resolve().parents[2]
CONFIG_PATH = ROOT / ".github" / "profile-config.json"


def build_thoranam(rows: list[dict], lang: str) -> str:
    """Render the festive mango-leaf Thoranam garland for all configured skill rows."""
    rng = random.Random(42)
    font_en_hdr = "Georgia,'Palatino Linotype',Palatino,'Noto Serif',serif"
    font_ta_hdr = "'Noto Sans Tamil','Nirmala UI',Latha,'Tamil Sangam MN','Noto Sans',sans-serif"
    font_leaf = "'Segoe UI','Helvetica Neue',Helvetica,Arial,'Noto Sans',sans-serif"

    all_skills = [skill for row in rows for skill in row.get("items", [])]
    if lang == "en":
        summary = ". ".join(f"{row['en']}: {', '.join(row['items'])}" for row in rows if row.get("items"))
        aria = f"Technologies I work with across {len(rows)} areas. {summary}."
    else:
        aria = f"நான் பயன்படுத்தும் {len(all_skills)} கருவிகள்: {', '.join(all_skills)}."

    row_step = 186
    svg_h = max(224, len(rows) * row_step + 38)

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 {svg_h}" width="960" height="{svg_h}" '
        f'role="img" aria-label="{escape(aria, quote=True)}">',
        '<defs><filter id="wob2" x="-4%" y="-4%" width="108%" height="108%">'
        '<feTurbulence type="fractalNoise" baseFrequency="0.06" numOctaves="2" seed="11" result="n"/>'
        '<feDisplacementMap in="SourceGraphic" in2="n" scale="2.4" xChannelSelector="R" yChannelSelector="G"/></filter>'
        '<filter id="grain" x="0" y="0" width="100%" height="100%">'
        '<feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves="2" seed="8"/>'
        '<feColorMatrix type="matrix" values="0 0 0 0 0.36  0 0 0 0 0.27  0 0 0 0 0.18  0.35 0 0 0 -0.09"/></filter></defs>',
        f'<rect width="960" height="{svg_h}" rx="18" fill="#f7f0df"/>'
        f'<rect width="960" height="{svg_h}" rx="18" filter="url(#grain)"/>',
    ]

    for r_idx, row in enumerate(rows):
        items = row.get("items", [])
        if not items:
            continue
        y_hdr = 38 + r_idx * row_step
        y0 = 76 + r_idx * row_step

        if lang == "en":
            parts.append(
                f'<text x="36" y="{y_hdr}" font-family="{font_en_hdr}" font-size="25" '
                f'font-weight="bold" font-style="italic" fill="#3a2d28" text-anchor="start">{escape(row["en"])}</text>'
            )
        else:
            parts.append(
                f'<text x="36" y="{y_hdr}" font-family="{font_ta_hdr}" font-size="23" '
                f'font-weight="bold" fill="#3a2d28" text-anchor="start">{escape(row["ta"])}</text>'
            )
        parts.append(
            f'<path d="M40 {y0} Q480 {y0 + 60} 920 {y0}" fill="none" stroke="#c4372c" '
            'stroke-width="3.5" stroke-linecap="round" filter="url(#wob2)"/>'
        )

        n = len(items)
        ts = [0.5] if n == 1 else [0.08 + i * (0.84 / (n - 1)) for i in range(n)]
        for c_idx, (t, label) in enumerate(zip(ts, items)):
            lx = round(40 + 880 * t)
            ly = round(y0 + 2 * t * (1 - t) * 60)
            hw = max(42.0, min(82.0, 24.0 + len(label) * 4.5))
            fill = "#2f6a42" if (r_idx + c_idx) % 2 == 0 else "#3f7d4e"
            dur = round(rng.uniform(5.0, 7.0), 1)
            begin = round(rng.uniform(0.2, 2.8), 1)
            parts.append(
                f'<g><animateTransform attributeName="transform" type="rotate" '
                f'values="-2.5 {lx} {ly};2.5 {lx} {ly};-2.5 {lx} {ly}" '
                f'keyTimes="0;0.5;1" calcMode="spline" keySplines="0.45 0.05 0.55 0.95;0.45 0.05 0.55 0.95" '
                f'dur="{dur}s" begin="{begin}s" repeatCount="indefinite"/>'
                f'<line x1="{lx}" y1="{ly}" x2="{lx}" y2="{ly + 16}" stroke="#c4372c" stroke-width="2.4"/>'
                f'<g transform="translate({lx} {ly + 16})">'
                f'<path d="M0 0 C{hw:.1f} 6 {hw:.1f} 57.6 0 80 C-{hw:.1f} 57.6 -{hw:.1f} 6 0 0Z" fill="{fill}" filter="url(#wob2)"/>'
                '<path d="M0 6 L0 74" stroke="#ffffff" stroke-opacity="0.28" stroke-width="2"/>'
                f'<text x="0" y="35.2" font-family="{font_leaf}" font-size="15" font-weight="700" fill="#fffaf0" text-anchor="middle">{escape(label)}</text>'
                "</g></g>"
            )

    parts.append("</svg>")
    return "\n".join(parts)


def main() -> None:
    cfg = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    rows = cfg.get("skills", [])
    if not rows:
        raise ValueError("No skills configured in .github/profile-config.json")

    for lang in ("en", "ta"):
        svg = build_thoranam(rows, lang)
        (ROOT / "assets" / lang / "thoranam.svg").write_text(svg, encoding="utf-8")
        sync_img_alts(lang, {"thoranam.svg": svg})

    total = sum(len(row.get("items", [])) for row in rows)
    print(f"Updated thoranam.svg ({total} skills across {len(rows)} rows)")


if __name__ == "__main__":
    main()
