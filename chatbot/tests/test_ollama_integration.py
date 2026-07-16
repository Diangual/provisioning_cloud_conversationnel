"""Tests pour l'intégration Ollama (mocked).

Vérifie que `run_turn` invoque `OllamaClient.chat_complete` et retourne le contenu attendu.
"""

from app import agent
from app.config import settings


def test_run_turn_with_ollama_mock(monkeypatch):
    # Forcer le provider ollama
    monkeypatch.setattr(settings, "model_provider", "ollama")

    # Mock de la méthode chat_complete pour retourner une structure attendue
    def fake_chat_complete(self, messages, tools=None, temperature=0.1):
        return {"choices": [{"message": {"content": "Bonjour depuis Ollama mock"}}]}

    monkeypatch.setattr(agent.OllamaClient, "chat_complete", fake_chat_complete)

    history = []
    reply = agent.run_turn(history, "Salut", user_id="u@example.com")
    assert "Bonjour depuis Ollama mock" in reply
