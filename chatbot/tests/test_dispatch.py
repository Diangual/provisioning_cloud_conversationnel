"""Vérifie le dispatch (sans réseau ni clé API)."""

import json

from app import agent
from app.config import settings


def test_simulated_dispatch_injects_contract_fields(monkeypatch):
    # Force le mode simulé (URL vide) quelle que soit la config .env locale.
    monkeypatch.setattr(settings, "dispatch_url", "")
    tool_input = {
        "intent": "create_storage",
        "resource_type": "s3_bucket",
        "environment": "dev",
        "dry_run": True,
        "params": {"name": "demo-bucket", "region": "us-east-1", "versioning": True},
    }
    result = agent._dispatch(tool_input, user_id="u@example.com")
    assert result["is_error"] is False
    body = json.loads(result["content"])
    assert body["simulated"] is True
    payload = body["payload"]
    # le contrat est complété côté chatbot : cloud + user_id (jamais de credentials)
    assert payload["cloud"] == "aws"
    assert payload["user_id"] == "u@example.com"
    assert payload["resource_type"] == "s3_bucket"
    assert "access_key" not in json.dumps(payload).lower()


def test_dispatch_to_real_url(monkeypatch):
    """Avec une URL, on POST et on relaie le statut + corps."""
    monkeypatch.setattr(settings, "dispatch_url", "http://example.test/webhook/provision")

    class FakeResp:
        status_code = 202
        text = '{"state":"pending"}'

    captured = {}

    def fake_post(url, json, timeout):  # noqa: A002
        captured["url"] = url
        captured["json"] = json
        return FakeResp()

    monkeypatch.setattr(agent.httpx, "post", fake_post)

    result = agent._dispatch(
        {"intent": "x", "resource_type": "s3_bucket", "environment": "dev", "dry_run": True,
         "params": {"region": "us-east-1"}},
        user_id="u@example.com",
    )
    assert result["is_error"] is False
    assert "202" in result["content"]
    assert captured["url"] == "http://example.test/webhook/provision"
    assert captured["json"]["cloud"] == "aws"
