
import os
from dataclasses import dataclass
from typing import Mapping, Optional


@dataclass(frozen=True)
class CompanyMemoryConfig:
    """Server-side memory configuration for one approved company."""

    company_id: str
    bank_env_var: str


# Only these two companies are permitted.
# Client requests must never provide arbitrary Hindsight bank IDs.
COMPANY_MEMORY_CONFIGS = {
    "technova": CompanyMemoryConfig(
        company_id="technova",
        bank_env_var="HINDSIGHT_TECHNOVA_BANK_ID",
    ),
    "cloudworks": CompanyMemoryConfig(
        company_id="cloudworks",
        bank_env_var="HINDSIGHT_CLOUDWORKS_BANK_ID",
    ),
}


def normalize_company_id(company_id: str) -> str:
    """Validate and normalize an approved company ID."""

    if not isinstance(company_id, str):
        raise ValueError("Company ID must be a string.")

    normalized_id = company_id.strip().lower()

    if normalized_id not in COMPANY_MEMORY_CONFIGS:
        raise ValueError("Unsupported company ID.")

    return normalized_id


def get_company_memory_config(
    company_id: str,
) -> CompanyMemoryConfig:
    """Return the server-controlled configuration for a company."""

    normalized_id = normalize_company_id(company_id)

    return COMPANY_MEMORY_CONFIGS[normalized_id]


def get_hindsight_bank_id(
    company_id: str,
    environ: Optional[Mapping[str, str]] = None,
) -> Optional[str]:
    """
    Resolve the Hindsight bank ID using server-side configuration.

    The bank ID is never accepted from a client request.
    Returns None when the relevant environment variable
    has not been configured yet.
    """

    config = get_company_memory_config(company_id)

    environment = os.environ if environ is None else environ

    bank_id = environment.get(config.bank_env_var)

    if bank_id is None:
        return None

    bank_id = bank_id.strip()

    return bank_id or None
