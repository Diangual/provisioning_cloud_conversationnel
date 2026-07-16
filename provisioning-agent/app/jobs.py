"""Store de jobs en mémoire (MVP).

⚠️ Volontairement simple : un dict thread-safe. En production, remplacer par
Redis + une vraie file (RQ / Celery / Temporal) pour la persistance, la reprise
sur incident et le scaling horizontal de l'agent. L'interface publique
(create / get / update) est conçue pour être réimplémentée sans toucher au reste.
"""

from __future__ import annotations

import threading
import uuid

from .schemas import JobState, JobStatus, ProvisionRequest
from .resources import get_spec


class JobStore:
    def __init__(self) -> None:
        self._jobs: dict[str, JobStatus] = {}
        # Requête d'origine conservée par job : nécessaire pour reconstruire le
        # workspace Terraform lors d'un destroy (mêmes module + variables + clé
        # de state). ⚠️ En mémoire (MVP) -> perdu au redémarrage ; un store
        # persistant (Redis / sidecar S3) la rendrait durable.
        self._requests: dict[str, ProvisionRequest] = {}
        self._lock = threading.Lock()

    def create(self, req: ProvisionRequest) -> JobStatus:
        spec = get_spec(req.resource_type)
        job = JobStatus(
            job_id=uuid.uuid4().hex,
            state=JobState.pending,
            resource_type=req.resource_type,
            resource_id=spec.derive_id(req),
            dry_run=req.dry_run,
            cost_estimate=spec.estimate_cost(req),
        )
        with self._lock:
            self._jobs[job.job_id] = job
            self._requests[job.job_id] = req
        return job

    def get(self, job_id: str) -> JobStatus | None:
        with self._lock:
            return self._jobs.get(job_id)

    def get_request(self, job_id: str) -> ProvisionRequest | None:
        with self._lock:
            return self._requests.get(job_id)

    def update(self, job_id: str, **fields) -> None:
        with self._lock:
            job = self._jobs.get(job_id)
            if job is None:
                return
            self._jobs[job_id] = job.model_copy(update=fields)


store = JobStore()
