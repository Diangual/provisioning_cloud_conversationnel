"""Vérifie le schéma de l'outil et l'absence d'éléments volatils dans le prompt."""

import re

from app.prompts import ALLOWED_REGIONS, PROVISION_TOOL, SYSTEM_PROMPT


def test_tool_is_strict_and_closed():
    assert PROVISION_TOOL["strict"] is True
    schema = PROVISION_TOOL["input_schema"]
    # strict exige additionalProperties:false à chaque niveau objet
    assert schema["additionalProperties"] is False
    assert schema["properties"]["params"]["additionalProperties"] is False


def test_tool_required_fields():
    schema = PROVISION_TOOL["input_schema"]
    assert set(schema["required"]) == {"intent", "cloud", "resource_type", "environment", "dry_run", "params"}
    # Aucun param strictement requis au niveau schéma : les params pertinents par
    # ressource sont enforced côté guardrails (region n'a pas de sens en vSphere).
    assert schema["properties"]["params"]["required"] == []


def test_region_enum_matches_allowlist():
    region = PROVISION_TOOL["input_schema"]["properties"]["params"]["properties"]["region"]
    assert region["enum"] == ALLOWED_REGIONS


def test_resource_enum():
    rt = PROVISION_TOOL["input_schema"]["properties"]["resource_type"]
    assert rt["enum"] == ["s3_bucket", "ec2_instance", "vsphere_vm"]


def test_cloud_enum():
    cloud = PROVISION_TOOL["input_schema"]["properties"]["cloud"]
    assert cloud["enum"] == ["aws", "vsphere"]


def test_system_prompt_has_no_volatile_tokens():
    # Le prompt doit être figé pour le prompt caching (pas de date/heure/uuid).
    assert not re.search(r"\d{4}-\d{2}-\d{2}", SYSTEM_PROMPT)
    for token in ("now(", "datetime", "uuid", "timestamp"):
        assert token.lower() not in SYSTEM_PROMPT.lower()


def test_security_rule_present():
    assert "credentials" in SYSTEM_PROMPT.lower()
    assert "JAMAIS" in SYSTEM_PROMPT
