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
    # Scope document-level rules after the app applies the shared green palette.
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
