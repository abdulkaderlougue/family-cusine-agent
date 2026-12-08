
from app.services.assistant import generate_reply


def handle_message(message: str) -> str:
    """Delegate incoming WhatsApp text to the AI assistant and its tools."""

    if not message or not message.strip():
        return "Je n'ai pas reçu de texte. Que souhaitez-vous préparer ? 😊"

    return generate_reply(message.strip())
