"""Streamlit interface for the secure enterprise knowledge assistant."""

from __future__ import annotations

import html
from typing import Any

import streamlit as st

from src.agent.graph import run_agent
from src.config import get_settings
from src.permissions.db import list_users
from src.permissions.rbac import get_user
from src.schemas import AgentResult


def _settings() -> Any:
    """Return application settings for the current Streamlit process."""
    return get_settings()


def _user_options(settings: Any) -> list[dict[str, Any]]:
    """Load simulated-login users from the local SQLite-backed store."""
    return list_users(settings)


def _render_citation(citation: Any) -> None:
    """Render a verified citation as a readable, clickable local anchor."""
    label = citation.citation
    anchor = f"source-{citation.doc_id}-{citation.chunk_id}".replace(" ", "-")
    st.markdown(
        f'<a href="#{html.escape(anchor)}">{html.escape(label)}</a>',
        unsafe_allow_html=True,
    )


def _render_sources(result: AgentResult) -> None:
    """Render retrieved passages and their metadata in expandable panels."""
    if not result.retrieved:
        return
    with st.expander(f"Sources autorisées ({len(result.retrieved)})", expanded=False):
        for item in result.retrieved:
            anchor = f"source-{item.doc_id}-{item.chunk_id}".replace(" ", "-")
            st.markdown(f'<div id="{html.escape(anchor)}"></div>', unsafe_allow_html=True)
            st.markdown(f"**{item.citation}**")
            st.caption(
                f"Département : {item.department} · Confidentialité : "
                f"{item.confidentiality} · Date : {item.date} · Statut : {item.status}"
            )
            st.write(item.snippet)


def _render_debug(result: AgentResult) -> None:
    """Render diagnostic details only when explicitly enabled."""
    with st.expander("Debug (désactivé par défaut)", expanded=False):
        st.json(
            {
                "error": result.error,
                "rewritten_query": result.rewritten_query,
                "injection_detected": result.injection_detected,
                "debug": result.debug,
            }
        )


def _render_result(result: AgentResult) -> None:
    """Render an assistant result, refusal notice, citations and sources."""
    if result.refused:
        st.warning(result.answer)
    else:
        st.markdown(result.answer)
    if result.citations:
        st.markdown("**Citations vérifiées**")
        for citation in result.citations:
            _render_citation(citation)
    _render_sources(result)
    if st.session_state.get("show_debug", False):
        _render_debug(result)


def main() -> None:
    """Run the Streamlit application."""
    st.set_page_config(
        page_title="Secure Enterprise Knowledge Assistant",
        page_icon="🔐",
        layout="wide",
    )
    settings = _settings()
    users = _user_options(settings)
    if not users:
        st.error("Aucun utilisateur synthétique n'est disponible.")
        return

    st.title("🔐 Secure Enterprise Knowledge Assistant")
    st.caption("Recherche documentaire RAG filtrée par les permissions RBAC.")

    with st.sidebar:
        st.header("Connexion simulée")
        labels = {
            f"{user['user_id']} — {user['name']} ({user['role']})": user for user in users
        }
        selected_label = st.selectbox("Utilisateur", list(labels))
        selected_user = labels[selected_label]
        user = get_user(selected_user["user_id"], settings)
        st.success(f"Rôle : {user.role}")
        st.write(f"Département : **{user.department}**")
        st.write(f"Confidentialité maximale : **{user.max_confidentiality}**")
        st.write("Départements autorisés :")
        st.write(", ".join(user.allowed_departments))
        st.session_state["show_debug"] = st.checkbox("Afficher le debug", value=False)

    if "messages" not in st.session_state:
        st.session_state.messages = []
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            if message["role"] == "user":
                st.markdown(message["content"])
            else:
                _render_result(message["result"])

    question = st.chat_input("Posez une question sur les documents autorisés…")
    if not question:
        return
    st.session_state.messages.append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.markdown(question)
    with st.chat_message("assistant"):
        with st.spinner("Recherche dans les documents autorisés…"):
            try:
                result = run_agent(selected_user["user_id"], question, settings=settings)
            except Exception as exc:
                st.error(f"Le traitement a échoué : {exc}")
                return
        _render_result(result)
    st.session_state.messages.append({"role": "assistant", "result": result})


if __name__ == "__main__":
    main()
