"""Immersive RecallX marketing-style overview, embedded as a self-contained page."""
from __future__ import annotations

import re
from pathlib import Path

import streamlit as st


ASSET_ROOT = Path(__file__).resolve().parents[1] / "assets"
LANDING_CSS_PATH = ASSET_ROOT / "landing.css"
LANDING_BODY_PATH = ASSET_ROOT / "landing.html"
LANDING_SCRIPT_PATH = ASSET_ROOT / "fx" / "landing.js"


@st.cache_resource(show_spinner=False)
def _load_landing_html() -> str:
    """Compose the landing document from versioned CSS, HTML, and JS assets."""
    css = LANDING_CSS_PATH.read_text(encoding="utf-8")
    body = LANDING_BODY_PATH.read_text(encoding="utf-8")
    script = LANDING_SCRIPT_PATH.read_text(encoding="utf-8")
    return (
        '<!doctype html><html lang="en"><head>'
        '<meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        f'<style>{css}</style></head><body>{body}'
        f'<script>{script}</script></body></html>'
    )


LANDING_HTML = _load_landing_html()

def _matching_brace(source: str, opening: int) -> int:
    """Return the closing brace for a CSS block."""
    depth = 0
    for index in range(opening, len(source)):
        if source[index] == "{":
            depth += 1
        elif source[index] == "}":
            depth -= 1
            if depth == 0:
                return index
    raise ValueError("Unbalanced CSS block in RecallX landing styles.")


def _scope_css(source: str) -> str:
    """Scope page styles so the landing page does not restyle Streamlit controls."""
    root = "#recallx-landing-root"
    # Scope document-level rules after the app applies the shared palette.
    source = re.sub(
        r"html\{[^{}]*\}",
        f"{root}{{scroll-behavior:auto;overflow-x:hidden;scroll-padding-top:88px}}",
        source,
        count=1,
    )
    source = re.sub(
        r"body\{([^{}]*)\}",
        lambda match: (
            f"{root}{{position:relative;isolation:isolate;min-height:100vh;"
            f"{match.group(1)}}}"
        ),
        source,
        count=1,
    )
    source = re.sub(
        r"body>\*:not\(#dust\)\{([^{}]*)\}",
        lambda match: f"{root}>*:not(#dust){{{match.group(1)}}}",
        source,
        count=1,
    )

    # Keep @import outside the rule parser, then scope ordinary selectors.
    imports = []
    while source.lstrip().startswith("@import"):
        stripped = source.lstrip()
        end = stripped.find(";")
        if end < 0:
            break
        imports.append(stripped[: end + 1])
        source = stripped[end + 1 :]

    def transform(block: str) -> str:
        output = []
        cursor = 0
        while cursor < len(block):
            opening = block.find("{", cursor)
            if opening < 0:
                output.append(block[cursor:])
                break
            header = block[cursor:opening].strip()
            closing = _matching_brace(block, opening)
            body = block[opening + 1 : closing]
            if header.startswith("@keyframes") or header.startswith("@-webkit-keyframes"):
                output.append(f"{header}{{{body}}}")
            elif header.startswith("@"):
                output.append(f"{header}{{{transform(body)}}}")
            else:
                selectors = []
                for selector in header.split(","):
                    selector = selector.strip()
                    if not selector:
                        continue
                    selectors.append(
                        selector if selector.startswith(root) else f"{root} {selector}"
                    )
                output.append(f"{','.join(selectors)}{{{body}}}")
            cursor = closing + 1
        return "".join(output)

    return "".join(imports) + transform(source)


def _landing_fragment() -> str:
    """Extract the trusted landing styles and body into a safe Streamlit fragment."""
    style_match = re.search(r"<style>(.*?)</style>", LANDING_HTML, flags=re.DOTALL)
    body_match = re.search(r"<body[^>]*>(.*?)</body>", LANDING_HTML, flags=re.DOTALL)
    if not style_match or not body_match:
        raise RuntimeError("RecallX landing HTML is missing its style or body block.")
    css = _scope_css(style_match.group(1))
    return (
        f"<style>{css}</style>"
        '<div id="recallx-landing-root">'
        f"{body_match.group(1)}"
        "</div>"
    )


def render_landing_page() -> None:
    """Render the landing page in the main document, without an iframe sandbox."""
    st.html(_landing_fragment(), unsafe_allow_javascript=True)
