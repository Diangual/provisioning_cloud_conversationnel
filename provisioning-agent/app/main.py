"""API de l'agent de provisioning (FastAPI).

Contrat exposé à n8n :
  POST /v1/provision        -> 202 {job_id, state: "pending", ...}   (async)
  GET  /v1/jobs/{job_id}     -> état courant (n8n poll ici)
  POST /v1/jobs/{job_id}/destroy -> détruit la ressource du job
  GET  /healthz

Flux d'un job :
  guardrails -> plan (toujours) -> [apply si dry_run=False ET allow_apply=True]
"""

from __future__ import annotations

from fastapi import BackgroundTasks, FastAPI, HTTPException

from .config import settings
from .guardrails import GuardrailViolation, cost_within_budget, validate
from .jobs import store
from .resources import get_spec, state_key
from .schemas import JobState, JobStatus, ProvisionRequest
from .terraform_runner import TerraformError, TerraformRunner

app = FastAPI(title="Multicloud Provisioning Agent", version="0.1.0")


@app.get("/healthz")
def healthz() -> dict:
    return {"status": "ok", "allow_apply": settings.allow_apply}


@app.post("/v1/provision", response_model=JobStatus, status_code=202)
def provision(req: ProvisionRequest, background: BackgroundTasks) -> JobStatus:
    # 1) Garde-fous serveur (jamais confiance au LLM).
    try:
        validate(req)
    except GuardrailViolation as exc:
        raise HTTPException(status_code=422, detail={"guardrail_violations": exc.reasons})

    # 2) Borne de budget.
    spec = get_spec(req.resource_type)
    est = spec.estimate_cost(req)
    if not cost_within_budget(est.monthly_usd, req.environment):
        raise HTTPException(
            status_code=422,
            detail={"reason": "budget dépassé", "monthly_usd": est.monthly_usd},
        )

    # 3) Job async : on rend la main immédiatement, n8n poll ensuite.
    job = store.create(req)
    background.add_task(_run_provision, job.job_id, req)
    return job


@app.get("/v1/jobs/{job_id}", response_model=JobStatus)
def get_job(job_id: str) -> JobStatus:
    job = store.get(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="job inconnu")
    return job


@app.post("/v1/jobs/{job_id}/destroy", response_model=JobStatus)
def destroy_job(job_id: str, background: BackgroundTasks) -> JobStatus:
    job = store.get(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="job inconnu")
    if store.get_request(job_id) is None:
        # Requête d'origine indisponible (ex: agent redémarré, store en mémoire).
        raise HTTPException(
            status_code=409,
            detail="impossible de détruire : requête d'origine introuvable (store en mémoire).",
        )
    # Destroy = mutation réelle -> soumis au même garde-fou global que l'apply.
    if not settings.allow_apply:
        raise HTTPException(
            status_code=403,
            detail="destroy réel désactivé (AGENT_ALLOW_APPLY=false).",
        )
    background.add_task(_run_destroy, job_id)
    store.update(job_id, state=JobState.pending, error=None)
    return store.get(job_id)  # type: ignore[return-value]


# --- Exécution en arrière-plan --------------------------------------------

def _runner_for(job: JobStatus, req: ProvisionRequest) -> TerraformRunner:
    key = state_key(req.environment, job.resource_id)
    return TerraformRunner(job_id=job.job_id, state_key=key)


def _run_provision(job_id: str, req: ProvisionRequest) -> None:
    job = store.get(job_id)
    if job is None:
        return
    store.update(job_id, state=JobState.running)
    spec = get_spec(req.resource_type)
    runner = _runner_for(job, req)
    try:
        runner.prepare(spec.module_name, spec.build_vars(req), req.cloud.value)
        runner.init()
        runner.plan()

        # apply réel uniquement si demandé ET autorisé par le garde-fou global.
        if req.dry_run or not settings.allow_apply:
            store.update(
                job_id,
                state=JobState.succeeded,
                outputs={"applied": False, "mode": "plan"},
                logs_tail=runner.logs[-30:],
            )
            return

        runner.apply()
        outputs = runner.outputs()
        store.update(
            job_id,
            state=JobState.succeeded,
            outputs={"applied": True, **outputs},
            logs_tail=runner.logs[-30:],
        )
    except (TerraformError, KeyError, Exception) as exc:  # noqa: BLE001
        store.update(job_id, state=JobState.failed, error=str(exc), logs_tail=runner.logs[-30:])
    finally:
        runner.cleanup()


def _run_destroy(job_id: str) -> None:
    job = store.get(job_id)
    req = store.get_request(job_id)
    if job is None or req is None:
        return
    store.update(job_id, state=JobState.running)
    spec = get_spec(req.resource_type)
    # Destroy ciblé : on reconstruit le MÊME workspace (module + vars) et on
    # pointe la MÊME clé de state isolée -> terraform charge le state existant
    # et détruit exactement cette ressource (pas de rayon d'impact élargi).
    key = state_key(req.environment, job.resource_id)
    runner = TerraformRunner(job_id=f"{job_id}-destroy", state_key=key)
    try:
        runner.prepare(spec.module_name, spec.build_vars(req), req.cloud.value)
        runner.init()
        runner.destroy()
        store.update(
            job_id,
            state=JobState.succeeded,
            outputs={"applied": False, "destroyed": True, "mode": "destroy"},
            logs_tail=runner.logs[-30:],
        )
    except (TerraformError, KeyError, Exception) as exc:  # noqa: BLE001
        store.update(job_id, state=JobState.failed, error=str(exc), logs_tail=runner.logs[-30:])
    finally:
        runner.cleanup()
