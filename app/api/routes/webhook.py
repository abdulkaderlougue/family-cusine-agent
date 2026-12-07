import hashlib
import hmac
import json
import logging
from fastapi import APIRouter, HTTPException, Query, Request

from app.core.config import settings
from app.integrations.whatsapp import send_text_message
from app.services.message_handler import handle_message

router = APIRouter(prefix="/webhooks", tags=["whatsapp"])
logger = logging.getLogger(__name__)


@router.get("/whatsapp")
def verify_whatsapp_webhook(
    hub_mode: str | None = Query(default=None, alias="hub.mode"),
    hub_verify_token: str | None = Query(default=None, alias="hub.verify_token"),
    hub_challenge: str | None = Query(default=None, alias="hub.challenge"),
):
    if hub_mode == "subscribe" and hub_verify_token == settings.whatsapp_verify_token:
        return int(hub_challenge) if hub_challenge and hub_challenge.isdigit() else hub_challenge or ""
    raise HTTPException(status_code=403, detail="Vérification WhatsApp refusée.")


def verify_signature(raw_body: bytes, signature: str | None) -> bool:
    if not settings.whatsapp_app_secret:
        # Useful for local development; configure the app secret before production.
        return settings.environment == "development"
    if not signature or not signature.startswith("sha256="):
        return False
    digest = hmac.new(settings.whatsapp_app_secret.encode(), raw_body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(f"sha256={digest}", signature)


@router.post("/whatsapp")
async def receive_whatsapp_webhook(request: Request):
    raw_body = await request.body()
    if not verify_signature(raw_body, request.headers.get("X-Hub-Signature-256")):
        raise HTTPException(status_code=401, detail="Signature invalide.")

    payload = json.loads(raw_body or b"{}")
    try:
        for entry in payload.get("entry", []):
            for change in entry.get("changes", []):
                value = change.get("value", {})
                for message in value.get("messages", []):
                    sender = message.get("from")
                    if not sender or message.get("type") != "text":
                        continue
                    if settings.allowed_numbers and sender not in settings.allowed_numbers:
                        logger.warning("Message ignoré : numéro non autorisé")
                        continue
                    incoming = message.get("text", {}).get("body", "").strip()
                    if not incoming:
                        continue
                    answer = handle_message(incoming)
                    await send_text_message(sender, answer)
    except Exception:
        logger.exception("Erreur lors du traitement du webhook WhatsApp")
        # Return 200 to avoid repeated delivery while we add durable queueing in a later iteration.
    return {"status": "received"}
