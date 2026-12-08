from __future__ import annotations

from typing import Any

import httpx

from app.core.config import settings


def _base_url() -> str:
    return settings.whatsapp_agent_base_url.rstrip("/") + "/"

def get_headers() -> dict:
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {settings.whatsapp_access_token}"
    }
    return headers

async def get_updates(
    *,
    offset: int | None = None,
    limit: int | None = None,
    timeout: int | None = None,
) -> dict[str, Any]:
    """Poll the WhatsApp Agent API for updates."""
    limit = limit if limit is not None else settings.whatsapp_agent_limit
    timeout = timeout if timeout is not None else settings.whatsapp_agent_timeout

    params: dict[str, str | int] = {
        "limit": limit,
        "timeout": timeout,
    }
    if offset is not None and offset:
        params["offset"] = offset

    url = f"{_base_url()}updates"
    async with httpx.AsyncClient(timeout=timeout + 15) as client:
        response = await client.get(url, params=params, headers=get_headers())
        response.raise_for_status()

        # if any message is found, we get an object else no content
        if response.status_code != 204:
            payload = response.json()
        else:
            # no content
            payload = None

    # if not isinstance(payload, dict):
    #     raise ValueError("La réponse WhatsApp Agent doit être un objet JSON.")
    return payload


async def send_text_message(to: str, body: str) -> dict[str, Any]:
    """Send a text message through the WhatsApp Agent API."""
    if not to:
        raise ValueError("Le destinataire WhatsApp est obligatoire.")
    if not body.strip():
        raise ValueError("Le contenu du message ne peut pas être vide.")

    url = f"{_base_url()}messages"
    payload = {
        "messaging_product": "whatsapp",
        "to": to,
        "type": "text",
        "text": {"body": body},
    }

    async with httpx.AsyncClient(timeout=20) as client:
        response = await client.post(url, headers=get_headers(), json=payload)
        response.raise_for_status()
        if not response.content:
            return {}
        return response.json()


def extract_text_messages(update_payload: dict[str, Any]):
    """Yield (sender, message_id, text) from a WhatsApp Agent updates response."""
    for entry in update_payload.get("entry", []):
        for change in entry.get("changes", []):
            if change.get("field") != "messages":
                continue

            value = change.get("value", {})
            for message in value.get("messages", []):
                # if msg_type != "text":
                #     continue

                sender = message.get("from")
                message_id = message.get("id")
                timestamp = message.get("timestamp")
                msg_type = message.get("type")
                # text
                if msg_type == "text":
                    # text message received from the user
                    text = message.get("text")
                    user_text = text.get("body").strip()

                    if sender and text:
                        yield sender, message_id, user_text
                # audio
                elif msg_type == "audio":
                    print("Audio functionality coming soon!!!")
                    continue 
                elif msg_type == "sticker":
                    print("Sticker functionality coming soon!!!")
                    continue
                elif msg_type == "image":
                    print("image functionality coming soon!!!")
                    continue 
                elif msg_type == "document":
                    print("Document functionality coming soon!!!")
                    continue 

