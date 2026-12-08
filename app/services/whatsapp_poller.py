from __future__ import annotations

import asyncio
import logging
from pathlib import Path

from app.core.config import settings
from app.integrations.whatsapp import get_updates, send_text_message, extract_text_messages
from app.services.message_handler import handle_message

logger = logging.getLogger(__name__)


def _read_offset() -> int | None:
    if settings.whatsapp_agent_initial_offset:
        return settings.whatsapp_agent_initial_offset
    path = Path(settings.whatsapp_agent_offset_file)
    if path.exists():
        value = path.read_text(encoding="utf-8").strip()
        return int(value) or None
    return None


def _save_offset(offset: int | None) -> None:
    if offset is None:
        return
    path = Path(settings.whatsapp_agent_offset_file)
    path.write_text(str(offset), encoding="utf-8")


async def poll_whatsapp_agent() -> None:
    """Long-poll WhatsApp Agent updates and respond to incoming text messages."""
    offset = _read_offset()
    logger.info("WhatsApp Agent polling démarré.")

    while True:
        try:
            updates = await get_updates(
                offset=offset,
                limit=settings.whatsapp_agent_limit,
                timeout=settings.whatsapp_agent_timeout,
            )

            if updates: # nothing is return when no message obtained 
                # Process the batch before advancing the offset. If processing fails,
                # the same batch can be received again on the next poll.
                for sender, message_id, incoming_text in extract_text_messages(updates):
                    logger.info("Message WhatsApp reçu (id=%s) (msg=%s).", message_id, incoming_text)
                    # answer = await asyncio.to_thread(handle_message, incoming_text)
                    # await send_text_message(sender, answer)

                next_offset = updates.get("next_offset")
                if next_offset is not None:
                    offset = int(next_offset)
                    await asyncio.to_thread(_save_offset, offset)

        except asyncio.CancelledError:
            raise
        except Exception:
            logger.exception("Erreur pendant la lecture ou le traitement WhatsApp Agent.")
            await asyncio.sleep(3)
