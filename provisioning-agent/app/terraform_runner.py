"""Wrapper subprocess autour du binaire Terraform.

Chaque job dispose de son PROPRE répertoire de travail et de sa PROPRE clé de
state S3 (isolation par ressource). On instancie un module versionné via un
fichier `main.tf` généré qui ne fait qu'appeler le module avec des variables —
on ne génère JAMAIS la logique d'infra elle-même à la volée.
"""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path
from typing import Any

from .config import settings


class TerraformError(RuntimeError):
    pass


def _backend_block() -> str:
    """Bloc backend S3, ou backend local si aucun bucket de state configuré."""
    if not settings.tf_state_bucket:
        return 'terraform {\n  backend "local" {}\n}\n'
    lock = f'\n    dynamodb_table = "{settings.tf_lock_table}"' if settings.tf_lock_table else ""
    return (
        "terraform {\n"
        '  backend "s3" {}\n'
        "}\n"
    )


def _provider_block(cloud: str, region: str) -> str:
    """Config du provider, générée dans le root (pas dans le module), selon le cloud.

    AWS : credentials via la chaîne standard AWS (env, profil, rôle, SSO) ;
          AGENT_AWS_PROFILE injecté si défini.
    vSphere : credentials via la chaîne standard vSphere
          (VSPHERE_SERVER / VSPHERE_USER / VSPHERE_PASSWORD dans l'environnement).
    """
    if cloud == "vsphere":
        ssl = "true" if settings.vsphere_allow_unverified_ssl else "false"
        return (
            "terraform {\n"
            "  required_providers {\n"
            "    vsphere = {\n"
            '      source  = "hashicorp/vsphere"\n'
            '      version = "~> 2.0"\n'
            "    }\n"
            "  }\n"
            "}\n\n"
            'provider "vsphere" {\n'
            f"  allow_unverified_ssl = {ssl}\n"
            "}\n"
        )

    # AWS (défaut)
    profile = f'\n  profile = "{settings.aws_profile}"' if settings.aws_profile else ""
    return (
        "terraform {\n"
        "  required_providers {\n"
        '    aws = {\n'
        '      source  = "hashicorp/aws"\n'
        '      version = "~> 5.0"\n'
        "    }\n"
        "  }\n"
        "}\n\n"
        'provider "aws" {\n'
        f'  region = "{region}"'
        f"{profile}\n"
        "}\n"
    )


def _root_module(module_name: str, tf_vars: dict[str, Any], cloud: str, region: str) -> str:
    """main.tf racine : provider (selon cloud) + appel du module + outputs."""
    rel = (settings.modules_dir / module_name).as_posix()
    var_lines = "\n".join(f"  {k} = {json.dumps(v)}" for k, v in tf_vars.items())
    return (
        f"{_provider_block(cloud, region)}\n"
        f'module "resource" {{\n'
        f'  source = "{rel}"\n'
        f"{var_lines}\n"
        f"}}\n\n"
        f'output "resource" {{\n'
        f"  value = module.resource\n"
        f"}}\n"
    )


class TerraformRunner:
    def __init__(self, job_id: str, state_key: str):
        self.job_id = job_id
        self.state_key = state_key
        self.dir: Path = settings.work_dir / job_id
        self.logs: list[str] = []

    # -- cycle de vie ------------------------------------------------------

    def prepare(self, module_name: str, tf_vars: dict[str, Any], cloud: str = "aws") -> None:
        # region (AWS) ou location (Azure) — sert au bloc provider AWS uniquement.
        region = str(tf_vars.get("region") or tf_vars.get("location") or settings.aws_region)
        self.dir.mkdir(parents=True, exist_ok=True)
        (self.dir / "backend.tf").write_text(_backend_block(), encoding="utf-8")
        (self.dir / "main.tf").write_text(
            _root_module(module_name, tf_vars, cloud, region), encoding="utf-8"
        )

    def init(self) -> None:
        args = ["init", "-input=false", "-no-color"]
        if settings.tf_state_bucket:
            args += [
                f"-backend-config=bucket={settings.tf_state_bucket}",
                f"-backend-config=key={self.state_key}",
                f"-backend-config=region={settings.tf_state_region}",
            ]
        self._run(args)

    def plan(self) -> None:
        self._run(["plan", "-input=false", "-no-color"])

    def apply(self) -> None:
        self._run(["apply", "-input=false", "-no-color", "-auto-approve"])

    def destroy(self) -> None:
        self._run(["destroy", "-input=false", "-no-color", "-auto-approve"])

    def outputs(self) -> dict[str, Any]:
        proc = self._run(["output", "-json", "-no-color"], capture=True)
        try:
            raw = json.loads(proc.stdout or "{}")
        except json.JSONDecodeError:
            return {}
        resource = raw.get("resource", {}).get("value", {})
        return resource if isinstance(resource, dict) else {"resource": resource}

    def cleanup(self) -> None:
        # On garde le state (distant), on jette seulement le workspace local.
        shutil.rmtree(self.dir, ignore_errors=True)

    # -- interne -----------------------------------------------------------

    def _run(self, args: list[str], capture: bool = False) -> subprocess.CompletedProcess:
        from .vault import get_aws_credentials_from_vault
        import os
        
        env = os.environ.copy()
        vault_creds = get_aws_credentials_from_vault()
        env.update(vault_creds)

        cmd = [settings.tf_binary, *args]
        self.logs.append("$ " + " ".join(cmd))
        try:
            proc = subprocess.run(
                cmd,
                cwd=self.dir,
                env=env,
                capture_output=True,
                text=True,
                timeout=settings.tf_timeout_seconds,
            )
        except subprocess.TimeoutExpired as exc:
            self.logs.append(f"!! timeout après {settings.tf_timeout_seconds}s")
            raise TerraformError(f"terraform {args[0]} a dépassé le timeout") from exc
        except FileNotFoundError as exc:
            raise TerraformError(
                f"binaire Terraform introuvable: {settings.tf_binary!r} (PATH ?)"
            ) from exc
        if proc.stdout:
            self.logs.extend(proc.stdout.splitlines())
        if proc.stderr:
            self.logs.extend(proc.stderr.splitlines())
        if proc.returncode != 0:
            raise TerraformError(f"terraform {args[0]} a échoué (code {proc.returncode})")
        return proc
 