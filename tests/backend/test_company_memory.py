
import pytest

from backend.app.services.company_memory import (
    normalize_company_id,
    get_company_memory_config,
    get_hindsight_bank_id,
)


def test_technova_has_its_own_configuration():
    config = get_company_memory_config("technova")

    assert config.company_id == "technova"
    assert config.bank_env_var == "HINDSIGHT_TECHNOVA_BANK_ID"


def test_cloudworks_has_its_own_configuration():
    config = get_company_memory_config("cloudworks")

    assert config.company_id == "cloudworks"
    assert config.bank_env_var == "HINDSIGHT_CLOUDWORKS_BANK_ID"


def test_company_id_is_normalized():
    assert normalize_company_id("  TECHNOVA ") == "technova"
    assert normalize_company_id(" CloudWorks ") == "cloudworks"


def test_technova_cannot_use_cloudworks_bank_setting():
    environment = {
        "HINDSIGHT_CLOUDWORKS_BANK_ID": "cloudworks-test-bank"
    }

    result = get_hindsight_bank_id(
        "technova",
        environ=environment,
    )

    assert result is None


def test_cloudworks_cannot_use_technova_bank_setting():
    environment = {
        "HINDSIGHT_TECHNOVA_BANK_ID": "technova-test-bank"
    }

    result = get_hindsight_bank_id(
        "cloudworks",
        environ=environment,
    )

    assert result is None


def test_each_company_resolves_its_own_bank():
    environment = {
        "HINDSIGHT_TECHNOVA_BANK_ID": "technova-test-bank",
        "HINDSIGHT_CLOUDWORKS_BANK_ID": "cloudworks-test-bank",
    }

    assert get_hindsight_bank_id(
        "technova", environ=environment
    ) == "technova-test-bank"

    assert get_hindsight_bank_id(
        "cloudworks", environ=environment
    ) == "cloudworks-test-bank"


def test_empty_bank_id_returns_none():
    environment = {
        "HINDSIGHT_TECHNOVA_BANK_ID": "   "
    }

    assert get_hindsight_bank_id(
        "technova", environ=environment
    ) is None


def test_unknown_company_is_rejected():
    with pytest.raises(ValueError):
        get_company_memory_config("unknown-company")


def test_arbitrary_bank_id_is_not_accepted():
    with pytest.raises(ValueError):
        get_hindsight_bank_id("attacker-supplied-bank")
