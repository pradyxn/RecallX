import httpx
import pytest

from frontend.services.api_client import APIError, HTTPAPIClient, build_api


def test_build_api_uses_mock_mode():
    assert build_api(mode="mock").mode == "mock"


def test_build_api_rejects_unknown_mode():
    with pytest.raises(ValueError):
        build_api(mode="other")


def test_http_client_maps_contract_error(monkeypatch):
    class FakeResponse:
        status_code = 503
        content = b"{}"
        is_error = True
        def json(self):
            return {"error": {"code": "HINDSIGHT_UNAVAILABLE", "message": "Memory unavailable", "details": {}}}

    class FakeClient:
        def __init__(self, *args, **kwargs): pass
        def __enter__(self): return self
        def __exit__(self, *args): return False
        def request(self, *args, **kwargs): return FakeResponse()

    monkeypatch.setattr(httpx, "Client", FakeClient)
    client = HTTPAPIClient()
    with pytest.raises(APIError) as caught:
        client.get_companies()
    assert caught.value.status_code == 503
    assert caught.value.code == "HINDSIGHT_UNAVAILABLE"
    assert str(caught.value) == "Memory unavailable"


def test_http_client_maps_connection_failure(monkeypatch):
    class FakeClient:
        def __init__(self, *args, **kwargs): pass
        def __enter__(self): return self
        def __exit__(self, *args): return False
        def request(self, *args, **kwargs): raise httpx.ConnectError("synthetic")

    monkeypatch.setattr(httpx, "Client", FakeClient)
    with pytest.raises(APIError) as caught:
        HTTPAPIClient().get_companies()
    assert caught.value.status_code == 503
    assert caught.value.code == "BACKEND_UNAVAILABLE"


def test_http_client_returns_success_json(monkeypatch):
    class FakeResponse:
        status_code = 200
        content = b"{\"items\": []}"
        is_error = False
        def json(self):
            return {"items": []}

    class FakeClient:
        def __init__(self, *args, **kwargs): pass
        def __enter__(self): return self
        def __exit__(self, *args): return False
        def request(self, *args, **kwargs):
            assert args[0] == "GET"
            assert args[1] == "/api/v1/companies"
            return FakeResponse()

    monkeypatch.setattr(httpx, "Client", FakeClient)
    assert HTTPAPIClient().get_companies() == {"items": []}
