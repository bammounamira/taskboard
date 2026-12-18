"""Tests for the debug router after the Bandit fixes (session 4)."""

import hashlib

import pytest


def test_etag_returns_md5_cache_key(client):
    response = client.get("/debug/etag", params={"text": "hello"})
    assert response.status_code == 200
    assert response.json() == {"etag": hashlib.md5(b"hello").hexdigest()}


def test_debug_requires_api_key(anonymous_client):
    response = anonymous_client.get("/debug/etag", params={"text": "hello"})
    assert response.status_code == 401


@pytest.mark.parametrize("path", ["/debug/ping", "/debug/calc", "/debug/admin"])
def test_dangerous_debug_endpoints_are_gone(client, path):
    response = client.get(path)
    assert response.status_code == 404
