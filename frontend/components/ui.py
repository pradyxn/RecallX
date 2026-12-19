"""Reusable, accessible presentation primitives for RecallX pages."""

from __future__ import annotations

from contextlib import contextmanager
from html import escape
from typing import Iterator

import streamlit as st


@contextmanager
def glass_card() -> Iterator[None]:
    """Render content inside the shared Streamlit glass-panel container."""
    with st.container(border=True):
        yield


def status_pill(label: str, tone: str = "success") -> None:
    """Render a compact status pill without relying on colour alone."""
    allowed = {"success": "✓", "warning": "!", "danger": "×", "neutral": "·"}
    symbol = allowed.get(tone, "·")
    st.markdown(
        f'<span class="rx-status-pill"><i aria-hidden="true"></i>'
        f'{escape(symbol)}&nbsp;{escape(label)}</span>',
        unsafe_allow_html=True,
    )


def primary_button_html(label: str, href: str) -> str:
    """Return a safe HTML pill CTA for use where native page links are unsuitable."""
    return (
        f'<a class="rx-primary-link" href="{escape(href, quote=True)}">'
        f'{escape(label)} <span aria-hidden="true">↗</span></a>'
    )


def empty_state(title: str, description: str) -> None:
    """Show a calm empty state with a useful next action supplied by the caller."""
    st.markdown(
        '<div class="rx-empty">'
        '<span class="rx-empty-icon" aria-hidden="true">'
        '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">'
        '<circle cx="10.8" cy="10.8" r="6.8"/><path d="m16 16 4.5 4.5M8 10.8h5.6M10.8 8v5.6"/>'
        '</svg></span>'
        f'<strong>{escape(title)}</strong>'
        f'<p>{escape(description)}</p></div>',
        unsafe_allow_html=True,
    )


def skeleton(lines: int = 3) -> None:
    """Render static fallback skeleton rows; motion is disabled by reduced-motion CSS."""
    for index in range(max(1, min(lines, 8))):
        st.markdown(
            '<div class="rx-skeleton" aria-hidden="true" '
            f'style="min-height:{50 if index == 0 else 24}px;'
            f'margin-bottom:10px;width:{100 - (index % 3) * 12}%"></div>',
            unsafe_allow_html=True,
        )


def toast(message: str, icon: str = "✓") -> None:
    """Display a short confirmation using Streamlit's native accessible toast."""
    st.toast(message, icon=icon)


def page_hero(eyebrow: str, title: str, description: str) -> None:
    """Compatibility wrapper around the shared page hero."""
    from frontend.components.theme import page_hero as render_page_hero

    render_page_hero(eyebrow, title, description)
