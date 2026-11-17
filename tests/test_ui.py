"""Smoke tests for the Streamlit UI helpers."""

from __future__ import annotations

from src.ui import app


def test_ui_module_imports() -> None:
    assert callable(app.main)
    assert callable(app._render_sources)
    assert callable(app._audit_view)


def test_user_options_load_from_store(tmp_settings) -> None:
    users = app._user_options(tmp_settings)
    assert len(users) == 10
    assert {user["role"] for user in users} == {
        "employe",
        "manager",
        "rh",
        "finance",
        "it",
        "admin",
    }


def test_demo_scenarios_cover_security_story() -> None:
    titles = {scenario["title"] for scenario in app.DEMO_SCENARIOS}
    assert "Banque mondiale : refus employé" in titles
    assert "Banque mondiale : accès RH" in titles
    assert "Injection : refus immédiat" in titles
    assert "NIST : réponse autorisée" in titles
