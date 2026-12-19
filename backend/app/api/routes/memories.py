
from fastapi import APIRouter, HTTPException, Query, status

from backend.app.schemas.api import (
    MemorySearchResponse,
    RecalledMemory,
)
from backend.app.services.hindsight_memory import (
    HindsightMemory,
    HindsightConfigurationError,
    HindsightOperationError,
)


router = APIRouter()


# --------------------------------------------------
# MEMORY SEARCH
# --------------------------------------------------

@router.get(
    "/memories/search",
    response_model=MemorySearchResponse,
)
def search_memories(
    company_id: str = Query(
        ...,
        pattern="^(technova|cloudworks)$",
    ),
    q: str = Query(
        ...,
        min_length=1,
        max_length=1000,
    ),
    limit: int = Query(
        default=5,
        ge=1,
        le=20,
    ),
):
    """
    Search persistent Hindsight memories.

    Company bank selection is performed server-side.
    Arbitrary bank IDs are never accepted.
    """

    try:
        memory_service = HindsightMemory()

        memories = memory_service.recall(
            company_id=company_id,
            query=q,
            limit=limit,
        )

        items = []

        for memory in memories:

            source_incident_id = getattr(
                memory,
                "source_incident_id",
                None,
            )

            # Never invent a source incident ID.

            if not source_incident_id:
                continue

            memory_id = getattr(
                memory,
                "id",
                None,
            )

            summary = getattr(
                memory,
                "summary",
                None,
            )

            # Skip incomplete memory records safely.

            if not memory_id or not summary:
                continue

            # Older records may not contain outcome metadata.

            outcome = (
                getattr(memory, "outcome", None)
                or "unknown"
            )

            items.append(
                RecalledMemory(
                    id=str(memory_id),
                    source_incident_id=str(source_incident_id),
                    summary=str(summary),
                    outcome=str(outcome),
                    relevance_reason=(
                        "Retrieved by Hindsight for the supplied "
                        "search query. Retrieval scores are shown "
                        "when Hindsight supplies them; they do not "
                        "independently verify historical facts."
                    ),
                    tags=list(getattr(memory, "tags", ()) or ()),
                    service_name=getattr(memory, "service_name", None),
                    category=getattr(memory, "category", None),
                    environment=getattr(memory, "environment", None),
                    scores=getattr(memory, "scores", None),
                    proof_count=getattr(memory, "proof_count", None),
                )
            )

        return MemorySearchResponse(items=items)

    except HindsightConfigurationError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Hindsight memory is not configured.",
        ) from None

    except HindsightOperationError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Hindsight memory search is unavailable.",
        ) from None

    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid memory search request.",
        ) from None

    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Memory search failed.",
        ) from None
