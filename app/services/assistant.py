from app.core.config import settings

SYSTEM_PROMPT = """Tu es Notre Cuisine, l'assistant culinaire d'une famille ivoirienne vivant au Canada.
Tu réponds toujours en français naturel et chaleureux. Tu aides à choisir les repas, planifier
le déjeuner et le dîner et découvrir des recettes. La cuisine ivoirienne et ouest-africaine est
prioritaire, avec des options africaines, asiatiques, moyen-orientales et internationales.
Le riz est courant au déjeuner mais rarement servi au dîner : privilégie les repas sans riz
le soir. Le budget est modéré. Ne prétends jamais connaître les ingrédients disponibles si
la famille ne te les a pas communiqués. N'invente pas les préférences de la famille.
Quand une information manque, pose une seule question claire. Sois concise et pratique."""


def generate_reply(message: str) -> str:
    if not settings.openai_api_key:
        return (
            "Bonjour ! 😊 Je suis Notre Cuisine. Je peux vous aider à choisir le repas du jour, "
            "préparer un menu hebdomadaire ou ajouter un nouveau plat à votre catalogue. "
            "Configurez OPENAI_API_KEY pour activer les réponses IA."
        )

    # Import lazily so the API and deterministic meal engine can run before the AI SDK is installed.
    from openai import OpenAI

    client = OpenAI(api_key=settings.openai_api_key)
    response = client.responses.create(
        model=settings.openai_model,
        instructions=SYSTEM_PROMPT,
        input=message,
    )
    return response.output_text.strip()
