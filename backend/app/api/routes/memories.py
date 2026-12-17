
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
    Clients cannot provide arbitrary Hindsight bank IDs.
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

            # The public API requires a source incident ID.
            # Do not invent one if Hindsight did not return it.
            if not memory.source_incident_id:
                continue

            items.append(
                RecalledMemory(
                    id=memory.id,
                    source_incident_id=memory.source_incident_id,
                    summary=memory.summary,
                    outcome="unknown",
                    relevance_reason=(
                        "Retrieved by Hindsight for the supplied "
                        "search query. No separate relevance score "
                        "or explanation was supplied."
                    ),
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
