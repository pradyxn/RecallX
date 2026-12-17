
from fastapi import APIRouter, HTTPException

from backend.app.db.database import get_connection
from backend.app.schemas.api import CompaniesResponse


router = APIRouter()


@router.get(
    "/companies",
    response_model=CompaniesResponse,
)
def get_companies():
    """Return the two approved RecallX companies."""

    try:
        with get_connection() as connection:
            rows = connection.execute(
                """
                SELECT id, name, description
                FROM companies
                ORDER BY id
                """
            ).fetchall()

        return {
            "items": [
                {
                    "id": row["id"],
                    "name": row["name"],
                    "description": row["description"],
                }
                for row in rows
            ]
        }

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Could not retrieve companies.",
        ) from None
