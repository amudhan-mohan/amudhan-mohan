"""Generate daily Thirukkural palm-leaf (olai) SVGs, toggle pills, and meaning cards."""

from __future__ import annotations

import argparse
from datetime import date, datetime
from html import escape
import json
from pathlib import Path
import textwrap
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]
DATA_PATH = ROOT / ".github" / "data" / "thirukkural.json"
TA_OLAI = ROOT / "assets" / "ta" / "olai.svg"
EN_OLAI = ROOT / "assets" / "en" / "olai.svg"
TA_BTN = ROOT / "assets" / "ta" / "olai-btn.svg"
EN_BTN = ROOT / "assets" / "en" / "olai-btn.svg"
TA_MEANING = ROOT / "assets" / "ta" / "olai-meaning.svg"
EN_MEANING = ROOT / "assets" / "en" / "olai-meaning.svg"

IST = ZoneInfo("Asia/Kolkata")
# Anchor so day-by-day progression cycles through all 1,330 kurals in order.
EPOCH = date(2026, 1, 1)


def split_couplet(text: str) -> list[str]:
    """Split an English couplet into at most two balanced lines."""
    text = " ".join(text.split())
    if ";" in text:
        first, second = text.split(";", 1)
        a, b = f"{first.strip()};", second.strip()
        if 15 < len(a) <= 78 and 15 < len(b) <= 78:
            return [a, b]
    for width in range(max(45, len(text) // 2), 82):
        lines = textwrap.wrap(text, width=width)
        if len(lines) <= 2:
            return lines
    return textwrap.wrap(text, width=74)[:2]


def wrap_lines(text: str, width: int) -> list[str]:
    """Wrap prose cleanly on word boundaries."""
    return textwrap.wrap(" ".join(text.split()), width=width) or [""]


def tamil_font_size(line1: str, line2: str) -> float:
    """Scale Tamil font size down smoothly for extra-long lines."""
    max_len = max(len(line1), len(line2))
    if max_len <= 34:
        return 25.0
    return round(max(18.5, 25.0 * 34.0 / max_len), 1)


def english_font_size(lines: list[str]) -> float:
    """Scale English font size down smoothly so lines stay inside the palm leaf."""
    max_len = max(len(line) for line in lines)
    if max_len <= 52:
        return 19.5
    return round(max(15.0, 19.5 * 52.0 / max_len), 1)


def render_shell(aria_label: str, body: str) -> str:
    """Wrap kural content in the shared palm-leaf (Olai Chuvadi) SVG template."""
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 820 256" width="820" height="256" '
        f'role="img" aria-label="{escape(aria_label, quote=True)}">\n'
        "<defs>"
        '<filter id="wob" x="-4%" y="-4%" width="108%" height="108%">'
        '<feTurbulence type="fractalNoise" baseFrequency="0.03" numOctaves="2" seed="4" result="n"/>'
        '<feDisplacementMap in="SourceGraphic" in2="n" scale="4" xChannelSelector="R" yChannelSelector="G"/>'
        "</filter>"
        '<filter id="wob2" x="-4%" y="-4%" width="108%" height="108%">'
        '<feTurbulence type="fractalNoise" baseFrequency="0.06" numOctaves="2" seed="11" result="n"/>'
        '<feDisplacementMap in="SourceGraphic" in2="n" scale="2.4" xChannelSelector="R" yChannelSelector="G"/>'
        "</filter>"
        '<filter id="grain" x="0" y="0" width="100%" height="100%">'
        '<feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves="2" seed="8"/>'
        '<feColorMatrix type="matrix" values="0 0 0 0 0.36  0 0 0 0 0.27  0 0 0 0 0.18  0.35 0 0 0 -0.09"/>'
        "</filter>"
        "</defs>\n"
        '<rect width="820" height="256" rx="18" fill="#f7f0df"/>'
        '<rect width="820" height="256" rx="18" filter="url(#grain)"/>\n'
        '<path d="M0 128 H82 M738 128 H820" stroke="#c4372c" stroke-width="5" '
        'stroke-linecap="round" filter="url(#wob2)"/>\n'
        '<g filter="url(#wob)">'
        '<path d="M24 28 Q410 14 796 28 L804 40 L804 216 L796 228 Q410 240 24 228 L16 216 L16 40Z" '
        'fill="#dccb94"/>'
        "</g>\n"
        '<g clip-path="url(#lf)">'
        '<path d="M24 28 Q410 14 796 28 L804 40 L804 216 L796 228 Q410 240 24 228 L16 216 L16 40Z" '
        'fill="#d5c283" opacity="0.5"/>'
        '<path d="M24 56 q200 5 400 0 t 380 0" fill="none" stroke="#9a8447" stroke-opacity="0.28" stroke-width="1.6"/>'
        '<path d="M24 92 q200 -5 400 0 t 380 0" fill="none" stroke="#9a8447" stroke-opacity="0.28" stroke-width="1.6"/>'
        '<path d="M24 128 q200 5 400 0 t 380 0" fill="none" stroke="#9a8447" stroke-opacity="0.28" stroke-width="1.6"/>'
        '<path d="M24 164 q200 -5 400 0 t 380 0" fill="none" stroke="#9a8447" stroke-opacity="0.28" stroke-width="1.6"/>'
        '<path d="M24 200 q200 5 400 0 t 380 0" fill="none" stroke="#9a8447" stroke-opacity="0.28" stroke-width="1.6"/>'
        "</g>\n"
        '<clipPath id="lf"><rect x="16" y="20" width="788" height="216"/></clipPath>\n'
        '<circle cx="84" cy="128" r="11" fill="#f7f0df" stroke="#8a7340" stroke-width="2.5"/>'
        '<circle cx="736" cy="128" r="11" fill="#f7f0df" stroke="#8a7340" stroke-width="2.5"/>\n'
        f"{body}"
        "</svg>"
    )


def thiruvalluvar_year(day: date) -> int:
    """Compute Thiruvalluvar Year (Thai 1 / Jan 15 boundary: +31 from Jan 15, +30 before)."""
    return day.year + 30 if (day.month == 1 and day.day < 15) else day.year + 31


def build_tamil_svg(kural: dict, tv_year: int) -> str:
    """Render the Tamil palm-leaf SVG for a single kural."""
    l1, l2 = kural["l1"], kural["l2"]
    size = tamil_font_size(l1, l2)
    header = f"திருக்குறள் {kural['n']}  ·  {kural['ch_ta']}"
    meta = f"{kural['sec_ta']}  ·  தினம் ஒரு குறள்  ·  திருவள்ளுவர் ஆண்டு {tv_year}"
    aria = f"திருக்குறள் {kural['n']} ({kural['ch_ta']}, திருவள்ளுவர் ஆண்டு {tv_year}): {l1} {l2}"
    font_ta = "'Noto Serif Tamil','Noto Sans Tamil','Nirmala UI',Latha,'Tamil Sangam MN',serif"
    font_ui = "'Noto Sans Tamil','Nirmala UI',Latha,'Tamil Sangam MN','Noto Sans',sans-serif"
    body = (
        f'<text x="410" y="64" font-family="{font_ui}" font-size="14.5" font-weight="600" '
        f'fill="#6b5226" text-anchor="middle">{escape(header)}</text>\n'
        '<g opacity="0">'
        '<animate attributeName="opacity" values="0;1" keyTimes="0;1" calcMode="spline" keySplines="0.22 1 0.36 1" dur="0.8s" begin="0.1s" fill="freeze"/>'
        '<animateTransform attributeName="transform" type="translate" values="0 6;0 0" keyTimes="0;1" calcMode="spline" keySplines="0.22 1 0.36 1" dur="0.8s" begin="0.1s" fill="freeze"/>'
        f'<text x="136" y="114" font-family="{font_ta}" font-size="{size}" font-weight="bold" '
        f'fill="#4a3416" text-anchor="start">{escape(l1)}</text>\n'
        f'<text x="136" y="156" font-family="{font_ta}" font-size="{size}" font-weight="bold" '
        f'fill="#4a3416" text-anchor="start">{escape(l2)}</text>'
        '</g>\n'
        f'<text x="410" y="198" font-family="{font_ui}" font-size="14" '
        f'fill="#6b5226" text-anchor="middle">{escape(meta)}</text>\n'
    )
    return render_shell(aria, body)


def build_english_svg(kural: dict, tv_year: int) -> str:
    """Render the English palm-leaf SVG for a single kural."""
    lines = split_couplet(kural["en"])
    line1 = lines[0]
    line2 = lines[1] if len(lines) > 1 else ""
    size = english_font_size(lines)
    header = f"Thirukkural {kural['n']}  ·  {kural['ch_en']}"
    meta = f"{kural['sec_en']}  ·  Daily Thirukkural  ·  Thiruvalluvar Year {tv_year}"
    aria = f"Thirukkural {kural['n']} ({kural['ch_en']}, Thiruvalluvar Year {tv_year}): {kural['en']}"
    font_serif = "Georgia,'Palatino Linotype',Palatino,'Noto Serif',serif"
    font_ui = "'Segoe UI','Helvetica Neue',Helvetica,Arial,'Noto Sans',sans-serif"
    body = (
        f'<text x="410" y="64" font-family="{font_ui}" font-size="14.5" font-weight="600" '
        f'fill="#6b5226" text-anchor="middle">{escape(header)}</text>\n'
        '<g opacity="0">'
        '<animate attributeName="opacity" values="0;1" keyTimes="0;1" calcMode="spline" keySplines="0.22 1 0.36 1" dur="0.8s" begin="0.1s" fill="freeze"/>'
        '<animateTransform attributeName="transform" type="translate" values="0 6;0 0" keyTimes="0;1" calcMode="spline" keySplines="0.22 1 0.36 1" dur="0.8s" begin="0.1s" fill="freeze"/>'
        f'<text x="124" y="114" font-family="{font_serif}" font-size="{size}" font-weight="bold" font-style="italic" '
        f'fill="#4a3416" text-anchor="start">{escape(line1)}</text>\n'
        f'<text x="124" y="152" font-family="{font_serif}" font-size="{size}" font-weight="bold" font-style="italic" '
        f'fill="#4a3416" text-anchor="start">{escape(line2)}</text>'
        '</g>\n'
        f'<text x="410" y="198" font-family="{font_ui}" font-size="14" '
        f'fill="#6b5226" text-anchor="middle">{escape(meta)}</text>\n'
    )
    return render_shell(aria, body)


def build_toggle_pill(kural: dict, lang: str) -> str:
    """Render the handcrafted clickable summary pill button for the Olai explanation."""
    if lang == "ta":
        label = f"குறள் {kural['n']}  ·  பொருள் & விளக்கம் காண்க"
        font = "'Segoe UI','Helvetica Neue',Helvetica,Arial,'Noto Sans Tamil','Nirmala UI',Latha,'Tamil Sangam MN',sans-serif"
        size = "15"
        width = 430
    else:
        label = f"Kural {kural['n']}  ·  Read explanation"
        font = "Georgia,'Palatino Linotype',Palatino,'Noto Serif',serif"
        size = "16"
        width = 320

    cx = width / 2
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} 42" width="{width}" height="42" '
        f'role="img" aria-label="{escape(label, quote=True)}">\n'
        "<defs>"
        '<filter id="wob2" x="-4%" y="-4%" width="108%" height="108%">'
        '<feTurbulence type="fractalNoise" baseFrequency="0.06" numOctaves="2" seed="11" result="n"/>'
        '<feDisplacementMap in="SourceGraphic" in2="n" scale="2.2" xChannelSelector="R" yChannelSelector="G"/>'
        "</filter>"
        "</defs>\n"
        f'<rect x="2" y="2" width="{width - 4}" height="38" rx="19" fill="#f7f0df" stroke="#8a7340" '
        'stroke-width="2.2" filter="url(#wob2)"/>'
        f'<text x="{cx:.1f}" y="26.5" font-family="{font}" font-size="{size}" font-weight="bold" '
        f'fill="#4a3416" text-anchor="middle">{escape(label)}</text>\n'
        "</svg>"
    )


def render_meaning_card(
    *,
    aria_label: str,
    header_text: str,
    header_font: str,
    sections: list[tuple[str, str, list[str], str, float, bool]],
) -> str:
    """Render an Olai Chuvadi (palm-leaf manuscript) commentary card matching olai.svg."""
    y = 104
    blocks: list[str] = []
    for s_idx, (title, title_font, lines, body_font, body_size, body_italic) in enumerate(sections):
        delay = round(0.1 + s_idx * 0.22, 2)
        blocks.append(
            f'<g opacity="0">'
            f'<animate attributeName="opacity" values="0;1" keyTimes="0;1" calcMode="spline" keySplines="0.22 1 0.36 1" dur="0.6s" begin="{delay}s" fill="freeze"/>'
        )
        blocks.append(
            f'<text x="124" y="{y}" font-family="{escape(title_font, quote=True)}" '
            f'font-size="15.5" font-weight="bold" fill="#1f4f30" text-anchor="start">{escape(title)}</text>'
        )
        y += 30
        style_attr = ' font-style="italic"' if body_italic else ""
        for line in lines:
            blocks.append(
                f'<text x="124" y="{y}" font-family="{escape(body_font, quote=True)}" '
                f'font-size="{body_size}"{style_attr} fill="#4a3416" text-anchor="start">{escape(line)}</text>'
            )
            y += 29
        blocks.append("</g>")
        y += 14

    svg_h = max(256, y + 36)
    leaf_bottom = svg_h - 28
    mid_y = svg_h // 2
    leaf_path = (
        f"M24 28 Q410 14 796 28 L804 40 L804 {leaf_bottom - 12} "
        f"L796 {leaf_bottom} Q410 {leaf_bottom + 12} 24 {leaf_bottom} "
        f"L16 {leaf_bottom - 12} L16 40Z"
    )

    veins_svg = "".join(
        f'<path d="M24 {vy} q200 {5 if i % 2 == 0 else -5} 400 0 t 380 0" '
        'fill="none" stroke="#9a8447" stroke-opacity="0.25" stroke-width="1.6"/>'
        for i, vy in enumerate(range(56, leaf_bottom - 14, 36))
    )

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 820 {svg_h}" width="820" height="{svg_h}" '
        f'role="img" aria-label="{escape(aria_label, quote=True)}">\n'
        "<defs>"
        '<filter id="wob" x="-4%" y="-4%" width="108%" height="108%">'
        '<feTurbulence type="fractalNoise" baseFrequency="0.03" numOctaves="2" seed="4" result="n"/>'
        '<feDisplacementMap in="SourceGraphic" in2="n" scale="4" xChannelSelector="R" yChannelSelector="G"/>'
        "</filter>"
        '<filter id="wob2" x="-4%" y="-4%" width="108%" height="108%">'
        '<feTurbulence type="fractalNoise" baseFrequency="0.06" numOctaves="2" seed="11" result="n"/>'
        '<feDisplacementMap in="SourceGraphic" in2="n" scale="2.4" xChannelSelector="R" yChannelSelector="G"/>'
        "</filter>"
        '<filter id="grain" x="0" y="0" width="100%" height="100%">'
        '<feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves="2" seed="8"/>'
        '<feColorMatrix type="matrix" values="0 0 0 0 0.36  0 0 0 0 0.27  0 0 0 0 0.18  0.35 0 0 0 -0.09"/>'
        "</filter>"
        f'<clipPath id="lf_m"><rect x="16" y="20" width="788" height="{svg_h - 40}"/></clipPath>'
        "</defs>\n"
        f'<rect width="820" height="{svg_h}" rx="18" fill="#f7f0df"/>'
        f'<rect width="820" height="{svg_h}" rx="18" filter="url(#grain)"/>\n'
        f'<path d="M0 {mid_y} H82 M738 {mid_y} H820" stroke="#c4372c" stroke-width="5" '
        'stroke-linecap="round" filter="url(#wob2)"/>\n'
        '<g filter="url(#wob)">'
        f'<path d="{leaf_path}" fill="#dccb94"/>'
        "</g>\n"
        '<g clip-path="url(#lf_m)">'
        f'<path d="{leaf_path}" fill="#d5c283" opacity="0.5"/>'
        f"{veins_svg}"
        "</g>\n"
        f'<circle cx="84" cy="{mid_y}" r="11" fill="#f7f0df" stroke="#8a7340" stroke-width="2.5"/>'
        f'<circle cx="736" cy="{mid_y}" r="11" fill="#f7f0df" stroke="#8a7340" stroke-width="2.5"/>\n'
        f'<text x="124" y="64" font-family="{escape(header_font, quote=True)}" '
        f'font-size="18.5" font-weight="bold" fill="#7a2119" text-anchor="start">{escape(header_text)}</text>\n'
        '<path d="M124 74 q150 4 300 -2" fill="none" stroke="#8a7340" stroke-width="2.2" stroke-linecap="round" filter="url(#wob2)"/>\n'
        + "\n".join(blocks)
        + "\n</svg>"
    )


def build_tamil_meaning_svg(kural: dict) -> str:
    """Render the Tamil commentary card SVG."""
    font_ta = "'Noto Sans Tamil','Nirmala UI',Latha,'Tamil Sangam MN','Noto Sans',sans-serif"
    mv_lines = wrap_lines(kural["mv"], 48)
    sp_lines = wrap_lines(kural["sp"], 48)
    header = f"திருக்குறள் {kural['n']}  ·  {kural['ch_ta']}  ({kural['sec_ta']})"
    aria = f"{header}. மு. வரதராசனார்: {kural['mv']} சாலமன் பாப்பையா: {kural['sp']}"
    return render_meaning_card(
        aria_label=aria,
        header_text=header,
        header_font=font_ta,
        sections=[
            ("மு. வரதராசனார் விளக்கம்", font_ta, mv_lines, font_ta, 18.0, False),
            ("சாலமன் பாப்பையா விளக்கம்", font_ta, sp_lines, font_ta, 18.0, False),
        ],
    )


def build_english_meaning_svg(kural: dict) -> str:
    """Render the English explanation and transliteration card SVG."""
    font_serif = "Georgia,'Palatino Linotype',Palatino,'Noto Serif',serif"
    font_ui = "'Segoe UI','Helvetica Neue',Helvetica,Arial,'Noto Sans',sans-serif"
    exp_lines = wrap_lines(kural["exp"], 50)
    tr_lines = [f"{kural['tr1']}  /", kural["tr2"]]
    header = f"Thirukkural {kural['n']}  ·  {kural['ch_en']}  ({kural['sec_en']})"
    aria = f"{header}. Meaning: {kural['exp']}"
    return render_meaning_card(
        aria_label=aria,
        header_text=header,
        header_font=font_serif,
        sections=[
            ("Meaning", font_ui, exp_lines, font_serif, 19.0, True),
            ("Transliteration", font_ui, tr_lines, font_serif, 17.0, True),
        ],
    )


def pick_kural(kurals: list[dict], kural_num: int | None, target_date: date | None) -> dict:
    """Pick a specific kural number or deterministically map a date across 1..1330."""
    if kural_num is not None:
        if not 1 <= kural_num <= len(kurals):
            raise ValueError(f"kural_num must be between 1 and {len(kurals)}")
        return kurals[kural_num - 1]
    day = target_date or datetime.now(IST).date()
    idx = (day.toordinal() - EPOCH.toordinal()) % len(kurals)
    return kurals[idx]


def main() -> None:
    parser = argparse.ArgumentParser(description="Update daily Thirukkural Olai SVGs, button pills, and meaning cards.")
    parser.add_argument("--kural", type=int, default=None, help="Explicit kural number (1-1330)")
    parser.add_argument("--date", type=date.fromisoformat, default=None, help="ISO date (YYYY-MM-DD)")
    args = parser.parse_args()

    day = args.date or datetime.now(IST).date()
    tv_year = thiruvalluvar_year(day)
    kurals = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    kural = pick_kural(kurals, args.kural, day)

    ta_olai = build_tamil_svg(kural, tv_year)
    en_olai = build_english_svg(kural, tv_year)
    ta_btn = build_toggle_pill(kural, "ta")
    en_btn = build_toggle_pill(kural, "en")
    ta_meaning = build_tamil_meaning_svg(kural)
    en_meaning = build_english_meaning_svg(kural)

    TA_OLAI.write_text(ta_olai, encoding="utf-8")
    EN_OLAI.write_text(en_olai, encoding="utf-8")
    TA_BTN.write_text(ta_btn, encoding="utf-8")
    EN_BTN.write_text(en_btn, encoding="utf-8")
    TA_MEANING.write_text(ta_meaning, encoding="utf-8")
    EN_MEANING.write_text(en_meaning, encoding="utf-8")

    from readme_sync import sync_img_alts

    sync_img_alts("ta", {"olai.svg": ta_olai, "olai-btn.svg": ta_btn, "olai-meaning.svg": ta_meaning})
    sync_img_alts("en", {"olai.svg": en_olai, "olai-btn.svg": en_btn, "olai-meaning.svg": en_meaning})
    print(f"Updated Olai SVGs & meaning cards to Thirukkural #{kural['n']} (TV {tv_year})")


if __name__ == "__main__":
    main()
