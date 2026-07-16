"""Store de sessions en mémoire (MVP).

Garde l'historique de messages par session. ⚠️ Volatile (perdu au redémarrage)
et non scalable horizontalement — à remplacer par Redis pour la prod.
"""

from __future__ import annotations

import threading


class SessionStore:
    def __init__(self) -> None:
        self._histories: dict[str, list[dict]] = {}
        self._lock = threading.Lock()

    def history(self, session_id: str) -> list[dict]:
        with self._lock:
            return self._histories.setdefault(session_id, [])

    def reset(self, session_id: str) -> None:
        with self._lock:
            self._histories.pop(session_id, None)


store = SessionStore()
