"""Small, pure helpers for stable company workspace and page navigation."""
from __future__ import annotations

from urllib.parse import quote, unquote


def resolve_workspace(
    current: str | None,
    companies: dict[str, str],
    query_value: str | None = None,
) -> str | None:
    """Prefer a valid URL workspace, then a valid session workspace, then first."""
    if not companies:
        return None
    query = unquote(query_value or "").strip().lower()
    by_id = {key.lower(): key for key in companies}
    by_name = {name.strip().lower().replace(" ", ""): key for key, name in companies.items()}
    if query in by_id:
        return by_id[query]
    if query in by_name:
        return by_name[query]
    return current if current in companies else next(iter(companies))


def workspace_query_slug(company_name: str) -> str:
    """Stable, URL-safe company query value."""
    return quote(company_name.strip().lower().replace(" ", ""), safe="-_")


def resolve_page_route(
    primary: str | None,
    legacy: str | None,
    routes: dict[str, str],
) -> str:
    """Resolve a known page route, falling back to the legacy alias then Home."""
    valid_routes = {"home"}
    valid_routes.update(str(route).strip().lower() for route in routes)
    for candidate in (primary, legacy):
        normalized = str(candidate or "").strip().lower()
        if normalized in valid_routes:
            return normalized
    return "home"


def is_active_page(route: str, active_page: str) -> bool:
    """Case-insensitive route active-state comparison."""
    return route.strip("/").lower() == active_page.strip("/").lower()
