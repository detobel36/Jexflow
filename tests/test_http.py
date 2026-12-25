from __future__ import annotations

from urllib.parse import parse_qs

import httpx
import pytest

from jexflow.errors import HTTPError
from jexflow.http import HTTPRequest, HTTPXClient


def test_httpx_client_success():
    def mock_handler(request: httpx.Request):
        return httpx.Response(200, text="Hello World", request=request)

    transport = httpx.MockTransport(mock_handler)
    raw_client = httpx.Client(transport=transport)
    client = HTTPXClient(client=raw_client)

    req = HTTPRequest(url="https://example.com")
    res = client.send(req)

    assert res.status_code == 200
    assert res.text == "Hello World"
    assert res.is_success is True


def test_httpx_client_error():
    def mock_handler(request: httpx.Request):
        return httpx.Response(404, text="Not Found", request=request)

    transport = httpx.MockTransport(mock_handler)
    raw_client = httpx.Client(transport=transport)
    client = HTTPXClient(client=raw_client)

    req = HTTPRequest(url="https://example.com/404")
    with pytest.raises(HTTPError) as exc_info:
        client.send(req)

    assert exc_info.value.status_code == 404


def test_httpx_client_per_request_timeout():
    passed_timeout = []

    def mock_handler(request: httpx.Request):
        # httpx Request extensions contain timeout if specified
        passed_timeout.append(request.extensions.get("timeout"))
        return httpx.Response(200, text="OK", request=request)

    transport = httpx.MockTransport(mock_handler)
    raw_client = httpx.Client(transport=transport)
    client = HTTPXClient(client=raw_client)

    req = HTTPRequest(url="https://example.com", timeout=5.0)
    res = client.send(req)
    assert res.status_code == 200
    assert len(passed_timeout) == 1
    assert passed_timeout[0] is not None
    assert passed_timeout[0].get("connect") == 5.0


def test_httpx_client_post_form_params_are_form_encoded():
    captured_requests = []

    def mock_handler(request: httpx.Request):
        captured_requests.append(request)
        return httpx.Response(200, text="OK", request=request)

    transport = httpx.MockTransport(mock_handler)
    client = HTTPXClient(client=httpx.Client(transport=transport))

    response = client.send(
        HTTPRequest(
            url="https://example.com/search",
            method="POST",
            params={"query": "French Stream", "page": "2"},
            params_location="form",
        ),
    )

    request = captured_requests[0]
    assert response.status_code == 200
    assert str(request.url) == "https://example.com/search"
    assert request.headers["content-type"] == "application/x-www-form-urlencoded"
    assert parse_qs(request.content.decode()) == {"query": ["French Stream"], "page": ["2"]}


def test_httpx_client_post_params_default_to_query_string():
    captured_requests = []

    def mock_handler(request: httpx.Request):
        captured_requests.append(request)
        return httpx.Response(200, text="OK", request=request)

    transport = httpx.MockTransport(mock_handler)
    client = HTTPXClient(client=httpx.Client(transport=transport))

    response = client.send(
        HTTPRequest(
            url="https://example.com/search",
            method="POST",
            params={"query": "French Stream"},
        ),
    )

    request = captured_requests[0]
    assert response.status_code == 200
    assert dict(request.url.params) == {"query": "French Stream"}
    assert request.content == b""


def test_httpx_client_non_post_params_remain_in_query_string():
    captured_requests = []

    def mock_handler(request: httpx.Request):
        captured_requests.append(request)
        return httpx.Response(200, text="OK", request=request)

    transport = httpx.MockTransport(mock_handler)
    client = HTTPXClient(client=httpx.Client(transport=transport))

    response = client.send(
        HTTPRequest(
            url="https://example.com/search",
            params={"query": "French Stream"},
        ),
    )

    request = captured_requests[0]
    assert response.status_code == 200
    assert dict(request.url.params) == {"query": "French Stream"}
    assert request.content == b""
