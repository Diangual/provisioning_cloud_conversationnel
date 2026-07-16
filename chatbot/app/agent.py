# # """Boucle conversationnelle Mistral (tool-use) + dispatch vers n8n.

# # Pattern : à chaque tour utilisateur, on appelle l'API Mistral. Le modèle répond soit en
# # texte (question de complétion) soit par un appel à `submit_provisioning_request`.
# # Dans ce dernier cas on dispatch la requête (POST n8n), on renvoie le résultat
# # comme tool_result, et Mistral formule la réponse finale à l'utilisateur.
# # """

# # from __future__ import annotations

# # import json
# # from typing import Any

# # import httpx
# # from mistralai.client.sdk import Mistral

# # from .config import settings
# # from .prompts import PROVISION_TOOL, SYSTEM_PROMPT

# # # Construction paresseuse : permet d'importer ce module (et de tester) sans clé API.
# # _client: Mistral | None = None


# # def _get_mistral_client() -> Mistral:
# #     """Retourne le client Mistral, initialisé paresseusement."""
# #     global _client
# #     if _client is None:
# #         # Le SDK Mistral lit MISTRAL_API_KEY depuis l'environnement par défaut
# #         _client = Mistral()
# #     return _client


# # def _dispatch(tool_input: dict[str, Any], user_id: str) -> dict[str, Any]:
# #     """Envoie la requête complète à l'orchestrateur. Retourne {content, is_error}."""
# #     payload = {**tool_input, "user_id": user_id}
# #     payload.setdefault("cloud", "aws")

# #     if not settings.dispatch_url:
# #         return {
# #             "content": json.dumps(
# #                 {
# #                     "simulated": True,
# #                     "message": "Aucun CHATBOT_DISPATCH_URL configuré — requête validée mais non envoyée.",
# #                     "payload": payload,
# #                 },
# #                 ensure_ascii=False,
# #             ),
# #             "is_error": False,
# #         }

# #     try:
# #         resp = httpx.post(settings.dispatch_url, json=payload, timeout=settings.request_timeout)
# #         return {
# #             "content": f"HTTP {resp.status_code}\n{resp.text}",
# #             "is_error": resp.status_code >= 400,
# #         }
# #     except httpx.HTTPError as exc:
# #         return {"content": f"Échec de l'envoi à l'orchestrateur : {exc}", "is_error": True}


# # def _format_messages(history: list[dict]) -> list[dict]:
# #     """Formate les messages pour l'API Mistral."""
# #     formatted = []
# #     for msg in history:
# #         role = msg.get("role")
# #         content = msg.get("content")

# #         if role == "user" and isinstance(content, list) and all(
# #             isinstance(c, dict) and c.get("type") == "tool_result" for c in content
# #         ):
# #             # Les tool_results doivent être formatés comme des messages 'tool'
# #             for tool_result in content:
# #                 formatted.append({
# #                     "role": "tool",
# #                     "tool_call_id": tool_result.get("tool_use_id"),
# #                     "name": "submit_provisioning_request",
# #                     "content": tool_result.get("content", ""),
# #                 })
# #         else:
# #             formatted.append({"role": role, "content": content})
# #     return formatted


# # def run_turn(history: list[dict], user_message: str, user_id: str) -> str:
# #     """Traite un tour utilisateur. Mute `history` en place. Retourne le texte assistant."""
# #     history.append({"role": "user", "content": user_message})

# #     client = _get_mistral_client()

# #     while True:
# #         formatted_messages = _format_messages(history)

# #         # Appel à l'API Mistral avec les outils (tool_choice="auto" en chaîne)
# #         response = client.chat.complete(
# #             model=settings.model_mistral,
# #             messages=formatted_messages,
# #             tools=[PROVISION_TOOL],
# #             tool_choice="auto",  # Utilisation directe de la chaîne "auto"
# #             temperature=settings.temperature,
# #             max_tokens=settings.max_tokens,
# #         )

# #         choice = response.choices[0]
# #         assistant_message = choice.message

# #         history.append({
# #             "role": "assistant",
# #             "content": assistant_message.content,
# #         })

# #         # Vérifier s'il y a des appels d'outils
# #         if assistant_message.tool_calls:
# #             tool_results = []

# #             for tool_call in assistant_message.tool_calls:
# #                 if tool_call.function.name == "submit_provisioning_request":
# #                     try:
# #                         tool_input = json.loads(tool_call.function.arguments)
# #                         result = _dispatch(tool_input, user_id)

# #                         tool_results.append({
# #                             "type": "tool_result",
# #                             "tool_use_id": tool_call.id,
# #                             "content": result["content"],
# #                             "is_error": result["is_error"],
# #                         })
# #                     except json.JSONDecodeError as exc:
# #                         tool_results.append({
# #                             "type": "tool_result",
# #                             "tool_use_id": tool_call.id,
# #                             "content": f"Erreur de parsing JSON : {exc}",
# #                             "is_error": True,
# #                         })

# #             if tool_results:
# #                 history.append({
# #                     "role": "tool",
# #                     "content": json.dumps(tool_results),
# #                     "tool_call_id": tool_results[0]["tool_use_id"],
# #                 })
# #                 continue

# #         return assistant_message.content or ""





# #v2 avec Mistral

# # """Boucle conversationnelle Mistral (tool-use) + dispatch vers n8n.

# # Pattern : à chaque tour utilisateur, on appelle l'API Mistral. Le modèle répond soit en
# # texte (question de complétion) soit par un appel à `submit_provisioning_request`.
# # Dans ce dernier cas on dispatch la requête (POST n8n), on renvoie le résultat
# # comme tool_result, et Mistral formule la réponse finale à l'utilisateur.
# # """

# # from __future__ import annotations

# # import json
# # from typing import Any

# # import httpx
# # from mistralai.client.sdk import Mistral

# # from .config import settings
# # from .prompts import PROVISION_TOOL, SYSTEM_PROMPT

# # _client: Mistral | None = None


# # def _get_mistral_client() -> Mistral:
# #     global _client
# #     if _client is None:
# #         _client = Mistral()
# #     return _client


# # def _dispatch(tool_input: dict[str, Any], user_id: str) -> dict[str, Any]:
# #     payload = {**tool_input, "user_id": user_id}
# #     payload.setdefault("cloud", "aws")

# #     if not settings.dispatch_url:
# #         return {
# #             "content": json.dumps(
# #                 {
# #                     "simulated": True,
# #                     "message": "Aucun CHATBOT_DISPATCH_URL configuré — requête validée mais non envoyée.",
# #                     "payload": payload,
# #                 },
# #                 ensure_ascii=False,
# #             ),
# #             "is_error": False,
# #         }

# #     try:
# #         resp = httpx.post(settings.dispatch_url, json=payload, timeout=settings.request_timeout)
# #         return {
# #             "content": f"HTTP {resp.status_code}\n{resp.text}",
# #             "is_error": resp.status_code >= 400,
# #         }
# #     except httpx.HTTPError as exc:
# #         return {"content": f"Échec de l'envoi à l'orchestrateur : {exc}", "is_error": True}


# # def _format_messages(history: list[dict]) -> list[dict]:
# #     """Formate les messages pour Mistral, en incluant le system prompt en tête."""
# #     formatted = []

# #     # Ajouter le system prompt en premier message
# #     formatted.append({"role": "system", "content": SYSTEM_PROMPT})

# #     for msg in history:
# #         role = msg.get("role")
# #         content = msg.get("content")

# #         if role == "user" and isinstance(content, list) and all(
# #             isinstance(c, dict) and c.get("type") == "tool_result" for c in content
# #         ):
# #             for tool_result in content:
# #                 formatted.append({
# #                     "role": "tool",
# #                     "tool_call_id": tool_result.get("tool_use_id"),
# #                     "name": "submit_provisioning_request",
# #                     "content": tool_result.get("content", ""),
# #                 })
# #         else:
# #             formatted.append({"role": role, "content": content})
# #     return formatted


# # def run_turn(history: list[dict], user_message: str, user_id: str) -> str:
# #     history.append({"role": "user", "content": user_message})

# #     client = _get_mistral_client()

# #     while True:
# #         formatted_messages = _format_messages(history)

# #         response = client.chat.complete(
# #             model=settings.model_mistral,
# #             messages=formatted_messages,
# #             tools=[PROVISION_TOOL],
# #             tool_choice="auto",
# #             temperature=settings.temperature,
# #             max_tokens=settings.max_tokens,
# #         )

# #         choice = response.choices[0]
# #         assistant_message = choice.message

# #         history.append({
# #             "role": "assistant",
# #             "content": assistant_message.content,
# #         })

# #         if assistant_message.tool_calls:
# #             tool_results = []
# #             for tool_call in assistant_message.tool_calls:
# #                 if tool_call.function.name == "submit_provisioning_request":
# #                     try:
# #                         tool_input = json.loads(tool_call.function.arguments)
# #                         result = _dispatch(tool_input, user_id)
# #                         tool_results.append({
# #                             "type": "tool_result",
# #                             "tool_use_id": tool_call.id,
# #                             "content": result["content"],
# #                             "is_error": result["is_error"],
# #                         })
# #                     except json.JSONDecodeError as exc:
# #                         tool_results.append({
# #                             "type": "tool_result",
# #                             "tool_use_id": tool_call.id,
# #                             "content": f"Erreur de parsing JSON : {exc}",
# #                             "is_error": True,
# #                         })

# #             if tool_results:
# #                 history.append({
# #                     "role": "tool",
# #                     "content": json.dumps(tool_results),
# #                     "tool_call_id": tool_results[0]["tool_use_id"],
# #                 })
# #                 continue

# #         return assistant_message.content or ""


# #v3 

# # """Boucle conversationnelle Mistral (tool-use) + dispatch vers n8n.

# # Pattern : à chaque tour utilisateur, on appelle l'API Mistral. Le modèle répond soit en
# # texte (question de complétion) soit par un appel à `submit_provisioning_request`.
# # Dans ce dernier cas on dispatch la requête (POST n8n), on renvoie le résultat
# # comme tool_result, et Mistral formule la réponse finale à l'utilisateur.

# # Si l'utilisateur confirme explicitement (oui, je confirme, etc.), on force l'appel
# # de l'outil pour éviter les messages vides.
# # """

# # from __future__ import annotations

# # import json
# # import re
# # from typing import Any

# # import httpx
# # from mistralai.client.sdk import Mistral

# # from .config import settings
# # from .prompts import PROVISION_TOOL, SYSTEM_PROMPT

# # _client: Mistral | None = None

# # # Expressions régulières pour détecter une confirmation
# # _CONFIRMATION_PATTERNS = [
# #     r"(?i)^oui$",
# #     r"(?i)^yes$",
# #     r"(?i)^je confirme",
# #     r"(?i)^c\'est bon",
# #     r"(?i)^ok$",
# #     r"(?i)^d\'accord",
# #     r"(?i)^valide",
# # ]


# # def _is_confirmation(text: str) -> bool:
# #     """Détecte si l'utilisateur a confirmé explicitement."""
# #     if not text:
# #         return False
# #     text_lower = text.strip().lower()
# #     for pattern in _CONFIRMATION_PATTERNS:
# #         if re.search(pattern, text_lower):
# #             return True
# #     return False


# # def _get_mistral_client() -> Mistral:
# #     global _client
# #     if _client is None:
# #         _client = Mistral()
# #     return _client


# # def _dispatch(tool_input: dict[str, Any], user_id: str) -> dict[str, Any]:
# #     payload = {**tool_input, "user_id": user_id}
# #     payload.setdefault("cloud", "aws")

# #     if not settings.dispatch_url:
# #         return {
# #             "content": json.dumps(
# #                 {
# #                     "simulated": True,
# #                     "message": "Aucun CHATBOT_DISPATCH_URL configuré — requête validée mais non envoyée.",
# #                     "payload": payload,
# #                 },
# #                 ensure_ascii=False,
# #             ),
# #             "is_error": False,
# #         }

# #     try:
# #         resp = httpx.post(settings.dispatch_url, json=payload, timeout=settings.request_timeout)
# #         return {
# #             "content": f"HTTP {resp.status_code}\n{resp.text}",
# #             "is_error": resp.status_code >= 400,
# #         }
# #     except httpx.HTTPError as exc:
# #         return {"content": f"Échec de l'envoi à l'orchestrateur : {exc}", "is_error": True}


# # def _format_messages(history: list[dict]) -> list[dict]:
# #     """Formate les messages pour Mistral, en incluant le system prompt en tête."""
# #     formatted = []
# #     formatted.append({"role": "system", "content": SYSTEM_PROMPT})

# #     for msg in history:
# #         role = msg.get("role")
# #         content = msg.get("content")
# #         tool_calls = msg.get("tool_calls")

# #         if role == "assistant":
# #             if content or tool_calls:
# #                 formatted.append({"role": role, "content": content, "tool_calls": tool_calls})
# #             continue

# #         if role == "user" and isinstance(content, list) and all(
# #             isinstance(c, dict) and c.get("type") == "tool_result" for c in content
# #         ):
# #             for tool_result in content:
# #                 formatted.append({
# #                     "role": "tool",
# #                     "tool_call_id": tool_result.get("tool_use_id"),
# #                     "name": "submit_provisioning_request",
# #                     "content": tool_result.get("content", ""),
# #                 })
# #         elif content is not None:
# #             formatted.append({"role": role, "content": content})

# #     return formatted


# # def run_turn(history: list[dict], user_message: str, user_id: str) -> str:
# #     history.append({"role": "user", "content": user_message})

# #     # Détecter si le message de l'utilisateur est une confirmation
# #     is_confirmation = _is_confirmation(user_message)

# #     client = _get_mistral_client()

# #     while True:
# #         formatted_messages = _format_messages(history)

# #         # Si l'utilisateur a confirmé, on force l'appel de l'outil
# #         tool_choice = "auto"
# #         if is_confirmation:
# #             # Forcer l'appel de l'outil spécifique
# #             tool_choice = {"type": "function", "function": {"name": "submit_provisioning_request"}}

# #         try:
# #             response = client.chat.complete(
# #                 model=settings.model_mistral,
# #                 messages=formatted_messages,
# #                 tools=[PROVISION_TOOL],
# #                 tool_choice=tool_choice,
# #                 temperature=settings.temperature,
# #                 max_tokens=settings.max_tokens,
# #             )
# #         except Exception as exc:
# #             # Si l'erreur est liée au format, on essaye sans forcer
# #             if is_confirmation and "invalid_tool_choice" in str(exc):
# #                 # Fallback : on réessaie avec tool_choice="auto"
# #                 response = client.chat.complete(
# #                     model=settings.model_mistral,
# #                     messages=formatted_messages,
# #                     tools=[PROVISION_TOOL],
# #                     tool_choice="auto",
# #                     temperature=settings.temperature,
# #                     max_tokens=settings.max_tokens,
# #                 )
# #             else:
# #                 raise

# #         choice = response.choices[0]
# #         assistant_message = choice.message

# #         # Vérifier que le message n'est pas vide
# #         if not assistant_message.content and not assistant_message.tool_calls:
# #             # Si le message est vide et qu'on attendait un outil, on force un nouvel essai
# #             if is_confirmation:
# #                 # Ajouter un message d'aide pour inciter le modèle
# #                 history.append({
# #                     "role": "user",
# #                     "content": "Veuillez confirmer en appelant l'outil submit_provisioning_request avec les paramètres collectés."
# #                 })
# #                 is_confirmation = True  # On reste en mode confirmation
# #                 continue
# #             else:
# #                 return "Je n'ai pas compris votre demande. Pouvez-vous reformuler ?"

# #         # Ajouter la réponse de l'assistant à l'historique
# #         history.append({
# #             "role": "assistant",
# #             "content": assistant_message.content or "",
# #             "tool_calls": assistant_message.tool_calls,
# #         })

# #         # Vérifier s'il y a des appels d'outils
# #         if assistant_message.tool_calls:
# #             tool_results = []

# #             for tool_call in assistant_message.tool_calls:
# #                 if tool_call.function.name == "submit_provisioning_request":
# #                     try:
# #                         tool_input = json.loads(tool_call.function.arguments)
# #                         result = _dispatch(tool_input, user_id)

# #                         tool_results.append({
# #                             "type": "tool_result",
# #                             "tool_use_id": tool_call.id,
# #                             "content": result["content"],
# #                             "is_error": result["is_error"],
# #                         })
# #                     except json.JSONDecodeError as exc:
# #                         tool_results.append({
# #                             "type": "tool_result",
# #                             "tool_use_id": tool_call.id,
# #                             "content": f"Erreur de parsing JSON : {exc}",
# #                             "is_error": True,
# #                         })

# #             if tool_results:
# #                 history.append({
# #                     "role": "tool",
# #                     "content": json.dumps(tool_results),
# #                     "tool_call_id": tool_results[0]["tool_use_id"],
# #                 })
# #                 continue

# #         # Retourner le texte final
# #         if assistant_message.content:
# #             return assistant_message.content
# #         else:
# #             return "La demande a été traitée avec succès."

# #     return "Réponse vide"



# #v4

# """Boucle conversationnelle Mistral (tool-use) + dispatch vers n8n.

# Pattern : à chaque tour utilisateur, on appelle l'API Mistral. Le modèle répond soit en
# texte (question de complétion) soit par un appel à `submit_provisioning_request`.
# Dans ce dernier cas on dispatch la requête (POST n8n), on renvoie le résultat
# comme tool_result, et Mistral formule la réponse finale à l'utilisateur.
# """

# from __future__ import annotations

# import json
# import re
# from typing import Any

# import httpx
# from mistralai.client.sdk import Mistral

# from .config import settings
# from .prompts import PROVISION_TOOL, SYSTEM_PROMPT

# _client: Mistral | None = None

# _CONFIRMATION_PATTERNS = [
#     r"(?i)^oui$",
#     r"(?i)^yes$",
#     r"(?i)^je confirme",
#     r"(?i)^c\'est bon",
#     r"(?i)^ok$",
#     r"(?i)^d\'accord",
#     r"(?i)^valide",
# ]


# def _is_confirmation(text: str) -> bool:
#     if not text:
#         return False
#     text_lower = text.strip().lower()
#     for pattern in _CONFIRMATION_PATTERNS:
#         if re.search(pattern, text_lower):
#             return True
#     return False


# def _get_mistral_client() -> Mistral:
#     global _client
#     if _client is None:
#         _client = Mistral()
#     return _client


# def _dispatch(tool_input: dict[str, Any], user_id: str) -> dict[str, Any]:
#     payload = {**tool_input, "user_id": user_id}
#     payload.setdefault("cloud", "aws")

#     if not settings.dispatch_url:
#         return {
#             "content": json.dumps(
#                 {
#                     "simulated": True,
#                     "message": "Aucun CHATBOT_DISPATCH_URL configuré — requête validée mais non envoyée.",
#                     "payload": payload,
#                 },
#                 ensure_ascii=False,
#             ),
#             "is_error": False,
#         }

#     try:
#         resp = httpx.post(settings.dispatch_url, json=payload, timeout=settings.request_timeout)
#         return {
#             "content": f"HTTP {resp.status_code}\n{resp.text}",
#             "is_error": resp.status_code >= 400,
#         }
#     except httpx.HTTPError as exc:
#         return {"content": f"Échec de l'envoi à l'orchestrateur : {exc}", "is_error": True}


# def _format_messages(history: list[dict]) -> list[dict]:
#     """Formate les messages pour Mistral avec le system prompt en tête."""
#     formatted = [{"role": "system", "content": SYSTEM_PROMPT}]

#     for msg in history:
#         role = msg.get("role")
#         content = msg.get("content")
#         tool_calls = msg.get("tool_calls")
#         tool_call_id = msg.get("tool_call_id")

#         if role == "assistant":
#             # On n'ajoute que les messages assistants qui ont du contenu ou des tool_calls
#             if content or tool_calls:
#                 formatted.append({"role": role, "content": content, "tool_calls": tool_calls})
#             # Sinon, on les ignore
#         elif role == "tool":
#             # Les messages tool doivent avoir un tool_call_id non nul
#             if tool_call_id:
#                 formatted.append({"role": role, "content": content, "tool_call_id": tool_call_id})
#             else:
#                 # Si l'ID est None, on l'ignore (ne devrait pas arriver)
#                 continue
#         elif content is not None:
#             formatted.append({"role": role, "content": content})

#     return formatted


# def run_turn(history: list[dict], user_message: str, user_id: str) -> str:
#     history.append({"role": "user", "content": user_message})

#     is_confirmation = _is_confirmation(user_message)
#     client = _get_mistral_client()

#     while True:
#         formatted_messages = _format_messages(history)

#         # Forcer l'appel d'outil si l'utilisateur a confirmé
#         tool_choice = "auto"
#         if is_confirmation:
#             tool_choice = {"type": "function", "function": {"name": "submit_provisioning_request"}}

#         try:
#             response = client.chat.complete(
#                 model=settings.model_mistral,
#                 messages=formatted_messages,
#                 tools=[PROVISION_TOOL],
#                 tool_choice=tool_choice,
#                 temperature=settings.temperature,
#                 max_tokens=settings.max_tokens,
#             )
#         except Exception as exc:
#             if is_confirmation and "invalid_tool_choice" in str(exc):
#                 # Fallback : réessayer sans forcer
#                 response = client.chat.complete(
#                     model=settings.model_mistral,
#                     messages=formatted_messages,
#                     tools=[PROVISION_TOOL],
#                     tool_choice="auto",
#                     temperature=settings.temperature,
#                     max_tokens=settings.max_tokens,
#                 )
#             else:
#                 raise

#         choice = response.choices[0]
#         assistant_message = choice.message

#         # Si le message assistant est vide, on gère
#         if not assistant_message.content and not assistant_message.tool_calls:
#             if is_confirmation:
#                 # Forcer un rappel
#                 history.append({
#                     "role": "user",
#                     "content": "Veuillez appeler l'outil submit_provisioning_request avec les paramètres."
#                 })
#                 is_confirmation = True
#                 continue
#             else:
#                 return "Je n'ai pas compris votre demande. Pouvez-vous reformuler ?"

#         # Ajouter la réponse de l'assistant à l'historique
#         history.append({
#             "role": "assistant",
#             "content": assistant_message.content or "",
#             "tool_calls": assistant_message.tool_calls,
#         })

#         # Traiter les appels d'outils
#         if assistant_message.tool_calls:
#             tool_results = []

#             for tool_call in assistant_message.tool_calls:
#                 if tool_call.function.name == "submit_provisioning_request":
#                     try:
#                         tool_input = json.loads(tool_call.function.arguments)
#                         result = _dispatch(tool_input, user_id)

#                         # Vérifier que l'ID de l'appel est valide
#                         if tool_call.id is None:
#                             raise ValueError("tool_call.id est None")

#                         tool_results.append({
#                             "type": "tool_result",
#                             "tool_use_id": tool_call.id,
#                             "content": result["content"],
#                             "is_error": result["is_error"],
#                         })
#                     except (json.JSONDecodeError, ValueError) as exc:
#                         tool_results.append({
#                             "type": "tool_result",
#                             "tool_use_id": tool_call.id,
#                             "content": f"Erreur de traitement : {exc}",
#                             "is_error": True,
#                         })

#             # Ajouter chaque résultat comme un message tool séparé
#             for result in tool_results:
#                 history.append({
#                     "role": "tool",
#                     "content": result["content"],
#                     "tool_call_id": result["tool_use_id"],
#                 })

#             # Continuer pour obtenir la réponse finale de l'assistant
#             continue

#         # Pas d'appel d'outil : retourner le texte de l'assistant
#         return assistant_message.content or ""

#     return "Réponse vide"


#v5 a utiliser pour Mistral 1.0.0 et plus, avec tool_choice="auto" et tool_use_id non nul

"""Boucle conversationnelle Mistral (tool-use) + dispatch vers n8n.

Pattern : à chaque tour utilisateur, on appelle l'API Mistral. Le modèle répond soit en
texte (question de complétion) soit par un appel à `submit_provisioning_request`.
Dans ce dernier cas on dispatch la requête (POST n8n), on renvoie le résultat
comme tool_result, et Mistral formule la réponse finale à l'utilisateur.

Fonctionnalités :
- Détection automatique des confirmations utilisateur avec forçage de tool_choice.
- Gestion robuste des erreurs API (rate limit, timeout, etc.) avec retry automatique.
- Formatage correct des messages pour l'API Mistral.
- Messages d'erreur clairs et exploitables par l'utilisateur.
"""

from __future__ import annotations

import json
import re
import time
from typing import Any

import httpx
from mistralai.client.sdk import Mistral

from .config import settings
from .prompts import PROVISION_TOOL, SYSTEM_PROMPT

_client: Mistral | None = None

# Expressions régulières pour détecter une confirmation
_CONFIRMATION_PATTERNS = [
    r"(?i)^oui$",
    r"(?i)^yes$",
    r"(?i)^je confirme",
    r"(?i)^c\'est bon",
    r"(?i)^ok$",
    r"(?i)^d\'accord",
    r"(?i)^valide",
    r"(?i)^go$",
    r"(?i)^lance",
    r"(?i)^cree",
]


def _is_confirmation(text: str) -> bool:
    """Détecte si l'utilisateur a confirmé explicitement."""
    if not text:
        return False
    text_lower = text.strip().lower()
    for pattern in _CONFIRMATION_PATTERNS:
        if re.search(pattern, text_lower):
            return True
    return False


def _get_mistral_client() -> Mistral:
    """Retourne le client Mistral, initialisé paresseusement."""
    global _client
    if _client is None:
        _client = Mistral()
    return _client


def _dispatch(tool_input: dict[str, Any], user_id: str) -> dict[str, Any]:
    """Envoie la requête complète à l'orchestrateur. Retourne {content, is_error}."""
    payload = {**tool_input, "user_id": user_id}
    payload.setdefault("cloud", "aws")

    if not settings.dispatch_url:
        return {
            "content": json.dumps(
                {
                    "simulated": True,
                    "message": "Aucun CHATBOT_DISPATCH_URL configuré — requête validée mais non envoyée.",
                    "payload": payload,
                },
                ensure_ascii=False,
            ),
            "is_error": False,
        }

    try:
        resp = httpx.post(settings.dispatch_url, json=payload, timeout=settings.request_timeout)
        return {
            "content": f"HTTP {resp.status_code}\n{resp.text}",
            "is_error": resp.status_code >= 400,
        }
    except httpx.HTTPError as exc:
        return {"content": f"Échec de l'envoi à l'orchestrateur : {exc}", "is_error": True}


def _format_messages(history: list[dict]) -> list[dict]:
    """Formate les messages pour Mistral avec le system prompt en tête.

    Validation :
        - Les messages assistant doivent avoir content ou tool_calls.
        - Les messages tool doivent avoir un tool_call_id non nul.
    """
    formatted = [{"role": "system", "content": SYSTEM_PROMPT}]

    for msg in history:
        role = msg.get("role")
        content = msg.get("content")
        tool_calls = msg.get("tool_calls")
        tool_call_id = msg.get("tool_call_id")

        if role == "assistant":
            if content or tool_calls:
                formatted.append({"role": role, "content": content, "tool_calls": tool_calls})
        elif role == "tool":
            if tool_call_id:
                formatted.append({"role": role, "content": content, "tool_call_id": tool_call_id})
        elif content is not None:
            formatted.append({"role": role, "content": content})

    return formatted


def _call_mistral_with_retry(
    client: Mistral,
    model: str,
    messages: list[dict],
    tools: list[dict],
    tool_choice: str | dict,
    temperature: float,
    max_tokens: int,
    max_retries: int = 3,
    initial_delay: float = 2.0,
) -> Any:
    """Appelle l'API Mistral avec retry automatique en cas d'erreur 429 (Rate Limit).

    Args:
        client: Client Mistral.
        model: Nom du modèle.
        messages: Messages formatés.
        tools: Liste des outils.
        tool_choice: Stratégie de choix d'outil.
        temperature: Température de génération.
        max_tokens: Nombre maximum de tokens.
        max_retries: Nombre maximal de tentatives.
        initial_delay: Délai initial avant la première retentative (en secondes).

    Returns:
        La réponse de l'API Mistral.

    Raises:
        L'exception originale si le nombre maximal de tentatives est atteint
        ou si l'erreur n'est pas un rate limit.
    """
    last_error = None

    for attempt in range(max_retries):
        try:
            return client.chat.complete(
                model=model,
                messages=messages,
                tools=tools,
                tool_choice=tool_choice,
                temperature=temperature,
                max_tokens=max_tokens,
            )
        except Exception as exc:
            error_str = str(exc)
            # Vérifier si c'est une erreur de rate limit (429)
            if "429" in error_str or "rate_limited" in error_str or "Rate limit" in error_str:
                wait_time = initial_delay * (2 ** attempt)
                if attempt < max_retries - 1:
                    time.sleep(wait_time)
                    continue
            # Vérifier si c'est une erreur de quota dépassé
            elif "quota" in error_str.lower() or "exceeded" in error_str.lower():
                # Ces erreurs ne sont généralement pas récupérables par retry
                raise RuntimeError(
                    "Quota API dépassé. Veuillez vérifier votre plan Mistral ou "
                    "basculer vers un autre modèle (Claude)."
                ) from exc
            last_error = exc
            # Si ce n'est pas une erreur de rate limit, on arrête les retries
            break

    # Si on arrive ici, c'est que toutes les tentatives ont échoué
    if last_error:
        raise last_error
    raise RuntimeError("Nombre maximal de tentatives dépassé.")


def _get_user_friendly_error(error: Exception) -> str:
    """Convertit une exception API en message utilisateur compréhensible."""
    error_str = str(error)

    if "429" in error_str or "rate_limited" in error_str:
        return (
            "⚠️ L'API Mistral a atteint sa limite de requêtes (Rate Limit).\n"
            "Veuillez patienter 2-3 minutes avant de réessayer, ou basculer sur Claude "
            "en modifiant CHATBOT_MODEL_PROVIDER=claude dans votre .env."
        )
    elif "authentication" in error_str.lower() or "api key" in error_str.lower():
        return "❌ Erreur d'authentification. Vérifiez votre clé MISTRAL_API_KEY."
    elif "quota" in error_str.lower() or "exceeded" in error_str.lower():
        return "❌ Quota API dépassé. Vérifiez votre plan Mistral."
    elif "timeout" in error_str.lower():
        return "⏱️ La requête a expiré. Veuillez réessayer."
    elif "404" in error_str:
        return "❌ Ressource non trouvée. Vérifiez l'URL de l'API."
    elif "invalid_tool_choice" in error_str:
        return "⚠️ Erreur de configuration d'outil. Reprenez la demande."
    else:
        return f"❌ Erreur technique : {error_str[:200]}..."


def run_turn(history: list[dict], user_message: str, user_id: str) -> str:
    """Traite un tour utilisateur. Mute `history` en place. Retourne le texte assistant."""
    history.append({"role": "user", "content": user_message})

    is_confirmation = _is_confirmation(user_message)
    client = _get_mistral_client()

    # Compteur pour éviter les boucles infinies (sécurité)
    max_iterations = 100
    iterations = 0

    while iterations < max_iterations:
        iterations += 1

        try:
            formatted_messages = _format_messages(history)

            # Déterminer tool_choice : forcer si confirmation, sinon auto
            tool_choice = "auto"
            if is_confirmation:
                tool_choice = {"type": "function", "function": {"name": "submit_provisioning_request"}}

            # Appel avec retry automatique pour les erreurs 429
            response = _call_mistral_with_retry(
                client=client,
                model=settings.model_mistral,
                messages=formatted_messages,
                tools=[PROVISION_TOOL],
                tool_choice=tool_choice,
                temperature=settings.temperature,
                max_tokens=settings.max_tokens,
                max_retries=3,
                initial_delay=2.0,
            )

        except Exception as exc:
            # Erreur API : retourner un message d'erreur clair
            return _get_user_friendly_error(exc)

        choice = response.choices[0]
        assistant_message = choice.message

        # Si le message assistant est vide
        if not assistant_message.content and not assistant_message.tool_calls:
            if is_confirmation:
                # En mode confirmation, on rappelle l'utilisateur
                history.append({
                    "role": "user",
                    "content": "Veuillez appeler l'outil submit_provisioning_request avec les paramètres collectés."
                })
                is_confirmation = True
                continue
            else:
                return "Je n'ai pas compris votre demande. Pouvez-vous reformuler ?"

        # Ajouter la réponse de l'assistant à l'historique
        history.append({
            "role": "assistant",
            "content": assistant_message.content or "",
            "tool_calls": assistant_message.tool_calls,
        })

        # Traiter les appels d'outils
        if assistant_message.tool_calls:
            tool_results = []

            for tool_call in assistant_message.tool_calls:
                if tool_call.function.name == "submit_provisioning_request":
                    try:
                        tool_input = json.loads(tool_call.function.arguments)
                        result = _dispatch(tool_input, user_id)

                        # Vérifier que l'ID de l'appel est valide
                        if tool_call.id is None:
                            raise ValueError("tool_call.id est None")

                        tool_results.append({
                            "type": "tool_result",
                            "tool_use_id": tool_call.id,
                            "content": result["content"],
                            "is_error": result["is_error"],
                        })
                    except (json.JSONDecodeError, ValueError) as exc:
                        tool_results.append({
                            "type": "tool_result",
                            "tool_use_id": tool_call.id,
                            "content": f"Erreur de traitement : {exc}",
                            "is_error": True,
                        })

            # Ajouter chaque résultat comme un message tool séparé
            for result in tool_results:
                history.append({
                    "role": "tool",
                    "content": result["content"],
                    "tool_call_id": result["tool_use_id"],
                })

            # Continuer pour obtenir la réponse finale de l'assistant
            continue

        # Pas d'appel d'outil : retourner le texte de l'assistant
        return assistant_message.content or ""

    return "⚠️ La conversation a atteint le nombre maximal d'itérations. Veuillez recommencer."