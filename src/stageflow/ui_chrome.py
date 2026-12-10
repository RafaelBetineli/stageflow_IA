"""Shared presentation for the StageFlow workspace and order list."""

from functools import lru_cache
from html import escape
from pathlib import Path

import streamlit as st


@lru_cache(maxsize=1)
def _stylesheet() -> str:
    return Path(__file__).with_name("workspace.css").read_text(encoding="utf-8")


def apply_workspace_style() -> None:
    st.html(f"<style>{_stylesheet()}</style>")


def workspace_header(title: str, description: str, *, show_drafts: bool = False) -> None:
    with st.container(
        key="sf_navigation", horizontal=True, vertical_alignment="center", gap="small",
    ):
        st.markdown(
            '<div class="sf-brand"><span class="sf-mark" aria-hidden="true">SF</span>'
            '<span>StageFlow</span></div>',
            unsafe_allow_html=True,
        )
        st.page_link("ui.py", label="Documentos")
        st.page_link("pages/1_pedidos.py", label="Pedidos")
        if show_drafts:
            st.markdown('<a class="sf-draft-link" href="#rascunhos">Rascunhos</a>', unsafe_allow_html=True)

    st.markdown(
        f'<header class="sf-masthead"><h1>{escape(title)}</h1>'
        f'<p>{escape(description)}</p></header>',
        unsafe_allow_html=True,
    )
