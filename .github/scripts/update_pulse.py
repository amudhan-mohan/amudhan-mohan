"""Update live GitHub repo metrics on project sticky notes and pulse strip SVGs."""

from __future__ import annotations

import argparse
from datetime import datetime
from html import escape, unescape
import json
import os
from pathlib import Path
import re
import textwrap
import urllib.request

ROOT = Path(__file__).resolve().parents[2]
USERNAME = "amudhan-mohan"

MONTHS_EN = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
MONTHS_TA = ["ஜன", "பிப்", "மார்", "ஏப்", "மே", "ஜூன்", "ஜூலை", "ஆக", "செப்", "அக்", "நவ", "டிச"]

SHARED_DEFS = (
    "<defs>"
    '<filter id="wob2" x="-4%" y="-4%" width="108%" height="108%">'
    '<feTurbulence type="fractalNoise" baseFrequency="0.06" numOctaves="2" seed="11" result="n"/>'
    '<feDisplacementMap in="SourceGraphic" in2="n" scale="2.4" xChannelSelector="R" yChannelSelector="G"/>'
    "</filter>"
    '<filter id="grain" x="0" y="0" width="100%" height="100%">'
    '<feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves="2" seed="8"/>'
    '<feColorMatrix type="matrix" values="0 0 0 0 0.36  0 0 0 0 0.27  0 0 0 0 0.18  0.35 0 0 0 -0.09"/>'
    "</filter>"
    '<filter id="soft" x="-10%" y="-10%" width="120%" height="130%">'
    '<feGaussianBlur stdDeviation="5"/>'
    "</filter>"
    "</defs>\n"
)


def fetch_json(url: str) -> object:
    headers = {"User-Agent": "amudhan-mohan-profile-updater", "Accept": "application/vnd.github+json"}
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=12) as resp:
        return json.loads(resp.read().decode("utf-8"))


def check_url_live(url: str) -> bool:
    try:
        req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "amudhan-mohan-profile-updater"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            return 200 <= resp.status < 400
    except Exception:
        return False


def format_month_year(iso_ts: str, lang: str) -> str:
    dt = datetime.fromisoformat(iso_ts.replace("Z", "+00:00"))
    months = MONTHS_TA if lang == "ta" else MONTHS_EN
    return f"{months[dt.month - 1]} ’{dt.strftime('%Y')}"


def format_month_day(iso_ts: str, lang: str) -> str:
    dt = datetime.fromisoformat(iso_ts.replace("Z", "+00:00"))
    months = MONTHS_TA if lang == "ta" else MONTHS_EN
    return f"{months[dt.month - 1]} {dt.day}"


def note_stamp(repo: dict | None, lang: str, accent: str) -> tuple[str, str]:
    """Return (label, color) for the bottom-right sticky note badge."""
    if not repo:
        return "", accent
    stars = int(repo.get("stargazers_count", 0))
    pushed = repo.get("pushed_at", "")
    if stars > 0:
        if lang == "ta":
            return f"★ {stars} · {format_month_year(pushed, lang) if pushed else 'நேரலை'}", accent
        return f"★ {stars}", accent
    if pushed:
        when = format_month_year(pushed, lang)
        return (f"புதுப்பிப்பு: {when}" if lang == "ta" else f"Updated {when}"), "#5b4636"
    return ("திறந்த மூலம்" if lang == "ta" else "Open source"), "#5b4636"


def build_recent_work_block(recent_repos: list[dict], lang: str, alts: list[str]) -> str:
    """Build the dynamic 4-card sticky-note block between RECENT_WORK markers."""
    lines = ["<!-- RECENT_WORK:START -->", '<div align="center">']
    for idx, (repo, alt_text) in enumerate(zip(recent_repos, alts), start=1):
        href = (repo.get("homepage") or "").strip()
        if not href.startswith("https://"):
            href = repo["html_url"]
        lines.append(
            f'  <a href="{escape(href, quote=True)}"><img src="assets/{lang}/recent-{idx}.svg" '
            f'alt="{escape(alt_text, quote=True)}" width="400"></a>'
        )
    lines.extend(["</div>", "<!-- RECENT_WORK:END -->"])
    return "\n".join(lines)


def replace_recent_block(readme_path: Path, new_block: str) -> None:
    content = readme_path.read_text(encoding="utf-8")
    pattern = re.compile(r"<!-- RECENT_WORK:START -->.*?<!-- RECENT_WORK:END -->", re.DOTALL)
    if not pattern.search(content):
        raise RuntimeError(f"Missing RECENT_WORK markers in {readme_path}")
    readme_path.write_text(pattern.sub(lambda _: new_block, content, count=1), encoding="utf-8")


def render_note_svg(
    *,
    aria_label: str,
    rotate: str,
    accent: str,
    title: str,
    title_font: str,
    title_size: int,
    pills: list[tuple[int, int, str]],
    desc_lines: list[str],
    desc_font: str,
    desc_size: float,
    desc_italic: bool,
    url_text: str,
    badge_text: str,
    badge_color: str,
    badge_font: str,
    doodle: str,
) -> str:
    pill_ink = "#8c5a00" if accent == "#b97a00" else accent
    pills_svg = "".join(
        f'<rect x="{x}" y="104" width="{w}" height="26" rx="13" fill="none" stroke="{accent}" '
        f'stroke-width="2" filter="url(#wob2)"/>'
        f'<text x="{x + w / 2:.1f}" y="121" font-family="{escape(badge_font, quote=True)}" '
        f'font-size="12.5" fill="{pill_ink}" text-anchor="middle">{escape(label)}</text>'
        for x, w, label in pills
    )
    style_attr = ' font-style="italic"' if desc_italic else ""
    desc_svg = "".join(
        f'<text x="50" y="{168 + i * 25}" font-family="{escape(desc_font, quote=True)}" '
        f'font-size="{desc_size}"{style_attr} fill="#3a2d28" text-anchor="start">{escape(line)}</text>'
        for i, line in enumerate(desc_lines)
    )
    badge_svg = (
        f'<text x="550" y="234" font-family="{escape(badge_font, quote=True)}" '
        f'font-size="12.5" font-weight="600" fill="{badge_color}" text-anchor="end">{escape(badge_text)}</text>'
        if badge_text
        else ""
    )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 286" width="600" height="286" '
        f'role="img" aria-label="{escape(aria_label, quote=True)}">\n'
        f"{SHARED_DEFS}"
        f'<g transform="rotate({rotate} 300 143)" opacity="0">\n'
        '<animate attributeName="opacity" values="0;1" keyTimes="0;1" calcMode="spline" keySplines="0.22 1 0.36 1" dur="0.6s" fill="freeze"/>\n'
        '<rect x="34" y="44" width="540" height="216" rx="6" fill="#000" opacity="0.14" filter="url(#soft)"/>\n'
        '<rect x="26" y="30" width="548" height="222" rx="6" fill="#fffaf0" filter="url(#wob2)"/>\n'
        '<rect x="26" y="30" width="548" height="222" rx="6" filter="url(#grain)"/>\n'
        f'<g transform="rotate(-3 300 32)" filter="url(#wob2)"><rect x="236" y="14" width="124" height="32" fill="{accent}" opacity="0.55"/></g>\n'
        f'<text x="50" y="82" font-family="{escape(title_font, quote=True)}" font-size="{title_size}" font-weight="bold" fill="#3a2d28" text-anchor="start">{escape(title)}</text>\n'
        f"{pills_svg}"
        f"{desc_svg}\n"
        '<text x="50" y="234" font-family="\'Segoe UI\',\'Helvetica Neue\',Helvetica,Arial,\'Noto Sans\',sans-serif" '
        f'font-size="12.5" fill="#7a6a5c" text-anchor="start">{escape(url_text)}</text>\n'
        f"{badge_svg}\n"
        f"{doodle}\n"
        "</g>\n</svg>"
    )


def fetch_portfolio_latest() -> tuple[str, int] | None:
    """Fetch the most recently updated project title and count from amudhanmohan.in/sitemap.xml."""
    try:
        req = urllib.request.Request(
            "https://www.amudhanmohan.in/sitemap.xml",
            headers={"User-Agent": "amudhan-mohan-profile-updater"},
        )
        xml_text = urllib.request.urlopen(req, timeout=8).read().decode("utf-8", "replace")
        urls = re.findall(
            r"<url>\s*<loc>(https://(?:www\.)?amudhanmohan\.in/projects/([^<]+))</loc>.*?<lastmod>([^<]+)</lastmod>",
            xml_text,
            re.DOTALL,
        )
        if not urls:
            return None
        urls.sort(key=lambda item: item[2], reverse=True)
        latest_url, latest_slug, _ = urls[0]
        title = latest_slug.replace("-", " ").title()
        try:
            page_req = urllib.request.Request(
                latest_url.replace("https://amudhanmohan.in", "https://www.amudhanmohan.in"),
                headers={"User-Agent": "amudhan-mohan-profile-updater"},
            )
            page_html = urllib.request.urlopen(page_req, timeout=8).read().decode("utf-8", "replace")
            m = re.search(r"<title>([^<]+)</title>", page_html, re.IGNORECASE)
            if m:
                raw_title = unescape(m.group(1)).split("|")[0].split("—")[0].strip()
                if raw_title:
                    title = raw_title
        except Exception:
            pass
        return title[:48], len(urls)
    except Exception:
        return None


def render_pulse_svg(
    repos: list[dict],
    lang: str,
    open_year: int | None,
    portfolio_latest: tuple[str, int] | None = None,
) -> str:
    """Render the compact recent GitHub & portfolio activity strip matching the parchment theme."""
    active = [r for r in repos if not r.get("fork") and r.get("name", "").lower() != USERNAME.lower()]
    top = active[:2]
    total_repos = len([r for r in repos if not r.get("fork")])

    font_ui = (
        "'Segoe UI','Helvetica Neue',Helvetica,Arial,'Noto Sans Tamil','Nirmala UI',Latha,'Tamil Sangam MN',sans-serif"
        if lang == "ta"
        else "'Segoe UI','Helvetica Neue',Helvetica,Arial,'Noto Sans',sans-serif"
    )
    font_serif = "Georgia,'Palatino Linotype',Palatino,'Noto Serif',serif"

    chunks = []
    for r in top:
        name = r["name"][:26]
        lang_tag = r.get("language") or "Code"
        when = format_month_day(r["pushed_at"], lang)
        chunks.append(f"{name} ({lang_tag} · {when})")

    if lang == "ta":
        prefix = "சமீபத்திய GitHub செயல்பாடு:"
        right_label = f"{total_repos} பொதுத் திட்டங்கள்" + (f" · {open_year} முதல்" if open_year else "")
        detail = "  ·  ".join(chunks) if chunks else "செயலில் உள்ளது"
        port_prefix = "இணையதளத் திட்டம் (amudhanmohan.in):"
        port_detail = f"{portfolio_latest[0]} ({portfolio_latest[1]} திட்டங்கள்)" if portfolio_latest else ""
        aria = f"{prefix} {detail}. {right_label}." + (f" {port_prefix} {port_detail}." if port_detail else "")
    else:
        prefix = "Recent GitHub activity:"
        right_label = f"{total_repos} public repos" + (f" · since {open_year}" if open_year else "")
        detail = "  ·  ".join(chunks) if chunks else "Active on GitHub"
        port_prefix = "Portfolio (amudhanmohan.in):"
        port_detail = f"{portfolio_latest[0]} ({portfolio_latest[1]} projects)" if portfolio_latest else ""
        aria = f"{prefix} {detail}. {right_label}." + (f" {port_prefix} {port_detail}." if port_detail else "")

    italic_attr = 'font-style="italic" ' if lang == "en" else ""
    detail_font = font_serif if lang == "en" else font_ui
    svg_h = 134 if portfolio_latest else 102
    portfolio_svg = (
        f'\n<text x="52" y="106" font-family="{font_ui}" font-size="15" text-anchor="start">'
        f'<tspan font-weight="bold" fill="#3a2d28">{escape(port_prefix)}</tspan>'
        f'<tspan dx="10" font-family="{detail_font}" {italic_attr}fill="#2d3b6b">{escape(port_detail)}</tspan>'
        "</text>"
        if portfolio_latest
        else ""
    )
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 820 {svg_h}" width="820" height="{svg_h}" '
        f'role="img" aria-label="{escape(aria, quote=True)}">\n'
        "<defs>"
        '<filter id="wob2" x="-4%" y="-4%" width="108%" height="108%">'
        '<feTurbulence type="fractalNoise" baseFrequency="0.06" numOctaves="2" seed="11" result="n"/>'
        '<feDisplacementMap in="SourceGraphic" in2="n" scale="2.0" xChannelSelector="R" yChannelSelector="G"/>'
        "</filter>"
        '<filter id="grain" x="0" y="0" width="100%" height="100%">'
        '<feTurbulence type="fractalNoise" baseFrequency="0.9" numOctaves="2" seed="8"/>'
        '<feColorMatrix type="matrix" values="0 0 0 0 0.36  0 0 0 0 0.27  0 0 0 0 0.18  0.35 0 0 0 -0.09"/>'
        "</filter>"
        "</defs>\n"
        f'<rect width="820" height="{svg_h}" rx="14" fill="#f7f0df"/>'
        f'<rect width="820" height="{svg_h}" rx="14" filter="url(#grain)"/>'
        f'<rect x="1.5" y="1.5" width="817" height="{svg_h - 3}" rx="13" fill="none" stroke="#dccb94" stroke-width="2" filter="url(#wob2)"/>\n'
        '<circle cx="34" cy="34" r="6" fill="none" stroke="#2f6a42" stroke-width="1.6" opacity="0">'
        '<animate attributeName="r" values="6;13;13" keyTimes="0;0.65;1" calcMode="spline" keySplines="0.16 1 0.3 1;0 0 1 1" dur="3.2s" repeatCount="indefinite"/>'
        '<animate attributeName="opacity" values="0.6;0;0" keyTimes="0;0.65;1" dur="3.2s" repeatCount="indefinite"/>'
        "</circle>"
        '<circle cx="34" cy="34" r="6" fill="#2f6a42" filter="url(#wob2)">'
        '<animate attributeName="opacity" values="1;0.55;1" keyTimes="0;0.5;1" calcMode="spline" keySplines="0.42 0 0.58 1;0.42 0 0.58 1" dur="3.2s" repeatCount="indefinite"/>'
        "</circle>\n"
        f'<text x="52" y="39" font-family="{font_ui}" font-size="15.5" text-anchor="start">'
        f'<tspan font-weight="bold" fill="#3a2d28">{escape(prefix)}</tspan>'
        f'<tspan dx="10" font-family="{detail_font}" {italic_attr}fill="#2f6a42">{escape(detail)}</tspan>'
        "</text>\n"
        f'<text x="52" y="72" font-family="{font_ui}" font-size="15" font-weight="600" fill="#5b4636" text-anchor="start">{escape(right_label)}</text>'
        f"{portfolio_svg}\n"
        "</svg>"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Update sticky note metrics and pulse strip SVGs.")
    parser.add_argument("--offline", action="store_true", help="Skip network calls and keep existing files if present")
    args = parser.parse_args()

    repos: list[dict] = []
    open_year: int | None = None
    renderping_live = False
    portfolio_latest: tuple[str, int] | None = None

    if not args.offline:
        try:
            user = fetch_json(f"https://api.github.com/users/{USERNAME}")
            if isinstance(user, dict) and user.get("created_at"):
                open_year = int(user["created_at"][:4])
        except Exception as exc:
            print(f"Warning: GitHub user fetch failed ({exc}).")
        try:
            data = fetch_json(f"https://api.github.com/users/{USERNAME}/repos?sort=pushed&per_page=100")
            if isinstance(data, list):
                repos = data
        except Exception as exc:
            print(f"Warning: GitHub API fetch failed ({exc}); keeping fallback state.")
        renderping_live = check_url_live("https://renderping.amudhanmohan.in/")
        portfolio_latest = fetch_portfolio_latest()

    if not repos:
        if (ROOT / "assets" / "en" / "pulse.svg").exists() and (ROOT / "assets" / "ta" / "pulse.svg").exists():
            print("No GitHub repo data available; keeping existing note and pulse SVGs.")
            return

    by_name = {r["name"].lower(): r for r in repos if isinstance(r, dict) and "name" in r}

    serif = "Georgia,'Palatino Linotype',Palatino,'Noto Serif',serif"
    sans_en = "'Segoe UI','Helvetica Neue',Helvetica,Arial,'Noto Sans',sans-serif"
    sans_ta = "'Noto Sans Tamil','Nirmala UI',Latha,'Tamil Sangam MN','Noto Sans',sans-serif"
    mixed_ta = "'Segoe UI','Helvetica Neue',Helvetica,Arial,'Noto Sans Tamil','Nirmala UI',Latha,'Tamil Sangam MN',sans-serif"

    doodle_au = '<g transform="translate(488 52)" fill="none" stroke="#2f6a42" stroke-width="3" stroke-linecap="round" filter="url(#wob2)"><rect width="40" height="64" rx="9"/><line x1="9" y1="16" x2="31" y2="16"/><line x1="9" y1="28" x2="31" y2="28" opacity="0.6"/><line x1="9" y1="40" x2="22" y2="40" opacity="0.4"/></g>'
    doodle_rp = '<g transform="translate(508 70)"><path d="M0 -22 C10 -6 15 2 15 9 A15 15 0 0 1 -15 9 C-15 2 -10 -6 0 -22Z" fill="#b97a00" filter="url(#wob2)"><animateTransform attributeName="transform" type="translate" values="0 -14;0 18;0 18" keyTimes="0;0.45;1" calcMode="spline" keySplines="0.4 0 1 1;0 0 1 1" dur="3s" repeatCount="indefinite"/><animate attributeName="opacity" values="0;1;0;0" keyTimes="0;0.1;0.48;1" dur="3s" repeatCount="indefinite"/></path></g><g transform="translate(508 120)" fill="none" stroke="#b97a00" stroke-width="2.4" filter="url(#wob2)"><ellipse rx="22" ry="6"/><ellipse rx="6" ry="2" opacity="0"><animate attributeName="rx" values="6;28;28" keyTimes="0;0.35;1" calcMode="spline" keySplines="0.16 1 0.3 1;0 0 1 1" dur="3s" begin="1.3s" repeatCount="indefinite"/><animate attributeName="ry" values="2;8;8" keyTimes="0;0.35;1" calcMode="spline" keySplines="0.16 1 0.3 1;0 0 1 1" dur="3s" begin="1.3s" repeatCount="indefinite"/><animate attributeName="opacity" values="0.75;0;0" keyTimes="0;0.35;1" dur="3s" begin="1.3s" repeatCount="indefinite"/></ellipse></g>'
    doodle_cgpa = '<g transform="translate(486 54)" fill="#2d3b6b" filter="url(#wob2)"><rect x="0" y="40" width="11" height="26" rx="3" opacity="0.45"/><rect x="17" y="24" width="11" height="42" rx="3" opacity="0.7"/><rect x="34" y="6" width="11" height="60" rx="3"/></g>'
    doodle_nptel = '<g transform="translate(508 84)" fill="none" stroke="#c4372c" stroke-width="4" stroke-linecap="round" stroke-linejoin="round" filter="url(#wob2)"><circle r="30" stroke-dasharray="150 40"/><path d="M-12 2 L-3 12 L14 -10"/></g>'

    active = [
        r for r in repos
        if isinstance(r, dict) and not r.get("fork") and r.get("name", "").lower() != USERNAME.lower()
    ]
    recent_repos = active[:4]

    serif = "Georgia,'Palatino Linotype',Palatino,'Noto Serif',serif"
    sans_en = "'Segoe UI','Helvetica Neue',Helvetica,Arial,'Noto Sans',sans-serif"
    mixed_ta = "'Segoe UI','Helvetica Neue',Helvetica,Arial,'Noto Sans Tamil','Nirmala UI',Latha,'Tamil Sangam MN',sans-serif"

    doodles = [
        '<g transform="translate(488 52)" fill="none" stroke="#2f6a42" stroke-width="3" stroke-linecap="round" filter="url(#wob2)"><rect width="40" height="64" rx="9"/><line x1="9" y1="16" x2="31" y2="16"/><line x1="9" y1="28" x2="31" y2="28" opacity="0.6"/><line x1="9" y1="40" x2="22" y2="40" opacity="0.4"/></g>',
        '<g transform="translate(508 70)"><path d="M0 -22 C10 -6 15 2 15 9 A15 15 0 0 1 -15 9 C-15 2 -10 -6 0 -22Z" fill="#b97a00" filter="url(#wob2)"><animateTransform attributeName="transform" type="translate" values="0 -14;0 18;0 18" keyTimes="0;0.45;1" calcMode="spline" keySplines="0.4 0 1 1;0 0 1 1" dur="3s" repeatCount="indefinite"/><animate attributeName="opacity" values="0;1;0;0" keyTimes="0;0.1;0.48;1" dur="3s" repeatCount="indefinite"/></path></g><g transform="translate(508 120)" fill="none" stroke="#b97a00" stroke-width="2.4" filter="url(#wob2)"><ellipse rx="22" ry="6"/><ellipse rx="6" ry="2" opacity="0"><animate attributeName="rx" values="6;28;28" keyTimes="0;0.35;1" calcMode="spline" keySplines="0.16 1 0.3 1;0 0 1 1" dur="3s" begin="1.3s" repeatCount="indefinite"/><animate attributeName="ry" values="2;8;8" keyTimes="0;0.35;1" calcMode="spline" keySplines="0.16 1 0.3 1;0 0 1 1" dur="3s" begin="1.3s" repeatCount="indefinite"/><animate attributeName="opacity" values="0.75;0;0" keyTimes="0;0.35;1" dur="3s" begin="1.3s" repeatCount="indefinite"/></ellipse></g>',
        '<g transform="translate(486 54)" fill="#2d3b6b" filter="url(#wob2)"><rect x="0" y="40" width="11" height="26" rx="3" opacity="0.45"/><rect x="17" y="24" width="11" height="42" rx="3" opacity="0.7"/><rect x="34" y="6" width="11" height="60" rx="3"/></g>',
        '<g transform="translate(508 84)" fill="none" stroke="#c4372c" stroke-width="4" stroke-linecap="round" stroke-linejoin="round" filter="url(#wob2)"><circle r="30" stroke-dasharray="150 40"/><path d="M-12 2 L-3 12 L14 -10"/></g>',
    ]
    accents = ["#2f6a42", "#b97a00", "#2d3b6b", "#c4372c"]
    rotates = ["-1.2", "1.0", "0.8", "-1.0"]

    from readme_sync import extract_aria_label, sync_img_alts

    for lang in ("en", "ta"):
        asset_dir = ROOT / "assets" / lang
        for old in list(asset_dir.glob("note-*.svg")) + list(asset_dir.glob("recent-*.svg")):
            old.unlink()

        alts: list[str] = []
        for idx, repo in enumerate(recent_repos):
            accent = accents[idx % len(accents)]
            rotate = rotates[idx % len(rotates)]
            doodle = doodles[idx % len(doodles)]

            raw_name = repo["name"]
            title = raw_name if len(raw_name) <= 26 else f"{raw_name[:24]}…"
            title_size = 26 if len(title) <= 18 else max(18, round(26 * 18 / len(title)))

            lang_tag = repo.get("language") or ("குறியீடு" if lang == "ta" else "Code")
            pill_labels = [lang_tag]
            homepage = (repo.get("homepage") or "").strip()
            if homepage.startswith(("http://", "https://")):
                pill_labels.append("நேரலை" if lang == "ta" else "Live")
            for topic in (repo.get("topics") or []):
                if len(pill_labels) >= 3:
                    break
                if len(topic) <= 12 and topic.lower() != lang_tag.lower():
                    pill_labels.append(topic)

            pills: list[tuple[int, int, str]] = []
            px = 50
            for plabel in pill_labels:
                pw = max(56, min(124, 24 + len(plabel) * 7))
                if px + pw > 455:
                    break
                pills.append((px, pw, plabel))
                px += pw + 10

            raw_desc = " ".join((repo.get("description") or "").split())
            if not raw_desc:
                raw_desc = (
                    "அமுதன் மோகன் உருவாக்கிய திறந்த மூலத் திட்டம்."
                    if lang == "ta"
                    else "Open-source project built by Amudhan Mohan."
                )
            desc_lines = textwrap.wrap(raw_desc, width=42)[:2]
            if len(desc_lines) == 2 and len(raw_desc) > len(" ".join(desc_lines)) + 2:
                desc_lines[1] = desc_lines[1][:39].rstrip() + "…"

            url_text = f"github.com/{USERNAME}/{raw_name}"
            if len(url_text) > 42:
                url_text = url_text[:40] + "…"

            badge_text, badge_color = note_stamp(repo, lang, accent)
            aria = f"{raw_name}: {raw_desc}"
            if lang == "ta":
                aria = f"{raw_name} ({lang_tag}): {raw_desc} · {badge_text}"

            svg_content = render_note_svg(
                aria_label=aria,
                rotate=rotate,
                accent=accent,
                title=title,
                title_font=serif if lang == "en" else mixed_ta,
                title_size=title_size,
                pills=pills,
                desc_lines=desc_lines,
                desc_font=serif if lang == "en" else mixed_ta,
                desc_size=16.5 if lang == "en" else 15.5,
                desc_italic=(lang == "en"),
                url_text=url_text,
                badge_text=badge_text,
                badge_color=badge_color,
                badge_font=sans_en if lang == "en" else mixed_ta,
                doodle=doodle,
            )
            (asset_dir / f"recent-{idx + 1}.svg").write_text(svg_content, encoding="utf-8")
            alts.append(extract_aria_label(svg_content) or raw_name)

        readme_path = ROOT / ("README.md" if lang == "ta" else "README.en.md")
        replace_recent_block(readme_path, build_recent_work_block(recent_repos, lang, alts))

        pulse_svg = render_pulse_svg(repos, lang, open_year, portfolio_latest)
        (asset_dir / "pulse.svg").write_text(pulse_svg, encoding="utf-8")
        sync_img_alts(lang, {"pulse.svg": pulse_svg})

    print(f"Updated {len(recent_repos)} dynamic recent-work notes and pulse SVGs (repos fetched: {len(repos)}).")


if __name__ == "__main__":
    main()
