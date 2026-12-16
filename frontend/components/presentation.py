"""Small presentation helpers; no backend dependencies."""

SEVERITY_LABELS = {
    "critical": "CRITICAL",
    "high": "HIGH",
    "medium": "MEDIUM",
    "low": "LOW",
}

OUTCOME_LABELS = {
    "confirmed_success": "Confirmed successful",
    "rejected": "Rejected",
    "attempted_failed": "Attempted — unsuccessful",
    "modified": "Modified",
    "not_investigated": "Not investigated",
    "pending": "Pending engineer review",
}


def severity_label(value: str | None) -> str:
    return SEVERITY_LABELS.get((value or "").lower(), "NOT SET")


def outcome_label(value: str | None) -> str:
    return OUTCOME_LABELS.get((value or "").lower(), (value or "Unknown").replace("_", " ").title())


def memory_display_allowed(memory_enabled: bool, recalled_memories: list | None) -> list:
    """Enforce the frontend's Memory OFF display rule even for malformed responses."""
    if not memory_enabled:
        return []
    return recalled_memories if isinstance(recalled_memories, list) else []
