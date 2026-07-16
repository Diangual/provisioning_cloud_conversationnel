import pytest
from fastapi.testclient import TestClient

import app.main as main
from app.config import settings
from app.main import app

client = TestClient(app)


def _new_ec2_job():
    r = client.post(
        "/v1/provision",
        json={
            "intent": "create_compute",
            "resource_type": "ec2_instance",
            "user_id": "u@example.com",
            "params": {"name": "web-srv", "region": "eu-west-1", "instance_type": "t3.micro", "count": 1},
        },
    )
    return r


@pytest.fixture(autouse=True)
def no_real_terraform(monkeypatch):
    """Neutralise l'exécution Terraform en arrière-plan pour les tests unitaires.

    On valide ici le CONTRAT HTTP, pas l'intégration Terraform (couverte
    séparément). Évite tout appel réseau / binaire pendant les tests.
    """
    monkeypatch.setattr(main, "_run_provision", lambda *a, **k: None)
    monkeypatch.setattr(main, "_run_destroy", lambda *a, **k: None)


def test_healthz():
    r = client.get("/healthz")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_provision_returns_job_and_rejects_bad_input():
    # requête valide -> 202 + job pending
    r = client.post(
        "/v1/provision",
        json={
            "intent": "create_storage",
            "resource_type": "s3_bucket",
            "user_id": "u@example.com",
            "params": {"name": "test-agent-bucket-123", "region": "us-east-1", "versioning": True},
        },
    )
    assert r.status_code == 202
    body = r.json()
    assert body["state"] == "pending"
    assert body["resource_id"] == "s3-test-agent-bucket-123"
    assert body["dry_run"] is True

    # le job est interrogeable
    job_id = body["job_id"]
    assert client.get(f"/v1/jobs/{job_id}").status_code == 200

    # requête invalide -> 422 guardrail
    bad = client.post(
        "/v1/provision",
        json={
            "intent": "create_storage",
            "resource_type": "s3_bucket",
            "user_id": "u@example.com",
            "params": {"name": "BAD NAME", "region": "moon-1"},
        },
    )
    assert bad.status_code == 422
    assert "guardrail_violations" in bad.json()["detail"]


def test_ec2_provision_accepted():
    r = _new_ec2_job()
    assert r.status_code == 202
    body = r.json()
    assert body["resource_id"] == "ec2-web-srv"
    assert body["cost_estimate"]["monthly_usd"] > 0


def test_vsphere_provision_accepted():
    r = client.post(
        "/v1/provision",
        json={
            "intent": "create_vm",
            "cloud": "vsphere",
            "resource_type": "vsphere_vm",
            "user_id": "u@example.com",
            "params": {"name": "app-vm", "num_cpus": 2, "memory_mb": 4096, "disk_gb": 40},
        },
    )
    assert r.status_code == 202
    assert r.json()["resource_id"] == "vsphere-app-vm"


def test_vsphere_rejects_wrong_cloud():
    # vsphere_vm avec cloud=aws -> 422 guardrail (incoherence).
    r = client.post(
        "/v1/provision",
        json={
            "intent": "create_vm",
            "cloud": "aws",
            "resource_type": "vsphere_vm",
            "user_id": "u@example.com",
            "params": {"name": "app-vm", "num_cpus": 2, "memory_mb": 4096, "disk_gb": 40},
        },
    )
    assert r.status_code == 422


def test_destroy_contract(monkeypatch):
    # job inconnu -> 404
    assert client.post("/v1/jobs/nope/destroy").status_code == 404

    job_id = _new_ec2_job().json()["job_id"]

    # garde-fou : destroy refusé si allow_apply=false
    monkeypatch.setattr(settings, "allow_apply", False)
    blocked = client.post(f"/v1/jobs/{job_id}/destroy")
    assert blocked.status_code == 403

    # autorisé si allow_apply=true -> 200 + repassage en pending
    monkeypatch.setattr(settings, "allow_apply", True)
    ok = client.post(f"/v1/jobs/{job_id}/destroy")
    assert ok.status_code == 200
    assert ok.json()["state"] == "pending"
