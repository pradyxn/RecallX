from frontend.components.navigation_state import (
    is_active_page,
    resolve_page_route,
    resolve_workspace,
    workspace_query_slug,
)


def test_workspace_prefers_query_parameter_over_session_state():
    companies = {"cloudworks": "CloudWorks", "technova": "TechNova"}
    assert resolve_workspace("cloudworks", companies, "technova") == "technova"


def test_workspace_query_accepts_company_display_name():
    companies = {"cloudworks": "CloudWorks", "technova": "TechNova"}
    assert resolve_workspace(None, companies, "TechNova") == "technova"


def test_workspace_falls_back_to_current_then_first():
    companies = {"cloudworks": "CloudWorks", "technova": "TechNova"}
    assert resolve_workspace("technova", companies) == "technova"
    assert resolve_workspace("invalid", companies) == "cloudworks"


def test_empty_company_list_has_no_selection():
    assert resolve_workspace("technova", {}) is None


def test_workspace_query_slug_is_stable():
    assert workspace_query_slug("Cloud Works") == "cloudworks"


def test_nav_active_state_is_case_insensitive():
    assert is_active_page("pages/2_AI_Investigation.py", "pages/2_ai_investigation.py")


def test_nav_non_active_route_is_false():
    assert not is_active_page("pages/1_Submit_Incident.py", "pages/2_AI_Investigation.py")


def test_page_route_prefers_valid_canonical_query():
    routes = {"submit": "pages/1_Submit_Incident.py", "memory": "pages/3_Memory_Explorer.py"}
    assert resolve_page_route("submit", "memory", routes) == "submit"


def test_page_route_falls_back_to_valid_legacy_query():
    routes = {"submit": "pages/1_Submit_Incident.py", "memory": "pages/3_Memory_Explorer.py"}
    assert resolve_page_route("unknown-route", "memory", routes) == "memory"


def test_page_route_defaults_home_for_unknown_queries():
    routes = {"submit": "pages/1_Submit_Incident.py", "memory": "pages/3_Memory_Explorer.py"}
    assert resolve_page_route("unknown-route", "also-unknown", routes) == "home"
