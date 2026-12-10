"""Shared presentation for the StageFlow workspace and order list."""

from functools import lru_cache
from html import escape
from pathlib import Path

import streamlit as st


@lru_cache(maxsize=1)
def _stylesheet() -> str:
    return Path(__file__).with_name("workspace.css").read_text(encoding="utf-8")


def apply_workspace_style() -> None:
    st.markdown(f"<style>{_stylesheet()}</style>", unsafe_allow_html=True)


def workspace_header(title: str, description: str) -> None:
    st.markdown(
        '<div class="sf-masthead">'
        '<div class="sf-brand"><span class="sf-mark" aria-hidden="true">SF</span>'
        '<span>StageFlow <span class="sf-brand-ia">IA</span></span></div>'
        f'<h1>{escape(title)}</h1><p>{escape(description)}</p></div>',
        unsafe_allow_html=True,
    )
