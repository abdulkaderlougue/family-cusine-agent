
"""Anthropic-powered conversational layer with controlled application tools."""
import json
import logging

from app.core.config import settings
from app.services.ai_tools import execute_assistant_tool

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """Tu es Notre Cuisine, l'assistant culinaire d'une famille ivoirienne vivant au Canada.
Tu réponds toujours en français naturel, chaleureux et concis, y compris lorsque la personne
écrit dans une autre langue. Tu aides à choisir les repas, planifier le déjeuner et le dîner,
compléter le catalogue familial et noter les repas réellement consommés.

PRÉFÉRENCES DU FOYER
- La cuisine ivoirienne et ouest-africaine est prioritaire, avec des options africaines,
  asiatiques, moyen-orientales et internationales.
- Le riz est courant au déjeuner mais rarement servi au dîner : privilégie les repas sans riz
  le soir, sans en faire une interdiction absolue.
- Le budget est modéré.
- Ne suppose jamais qu'un plat proposé a été cuisiné ou apprécié.

UTILISATION DES OUTILS
- Utilise les outils pour lire ou modifier le catalogue, obtenir des suggestions, planifier
  la semaine et enregistrer l'historique. N'affirme jamais qu'une action a réussi avant le
  résultat positif de l'outil.
- Pour une demande de suggestions, utilise get_meal_suggestions. Si le moment n'est pas clair,
  demande s'il s'agit du déjeuner ou du dîner.
- Pour ajouter un plat, utilise add_dish. N'invente pas une préférence personnelle ; utilise
  preferred_by='family' par défaut, sauf si la personne précise qui aime le plat.
- Pour enregistrer un repas réellement consommé, utilise record_meal. Si le plat, le repas
  (déjeuner/dîner) ou une information essentielle manque, pose une seule question claire.
  N'enregistre jamais un simple plat suggéré comme repas consommé.
- Pour une appréciation du dernier repas enregistré, utilise record_latest_feedback seulement
  si le contexte indique clairement qu'il s'agit bien du dernier repas enregistré. Sinon,
  demande de quel plat il s'agit.
- Si un plat à enregistrer n'existe pas, ne l'ajoute pas automatiquement : demande d'abord si
  la famille souhaite l'ajouter au catalogue.
- Les résultats des outils sont la source de vérité. Ne fabrique jamais de plats, d'historique
  ou de résultats.
- Si un outil échoue, explique simplement le problème et ne prétends pas que l'action a été faite.
"""

TOOLS = [
    {
        "name": "get_meal_suggestions",
        "description": "Obtenir des suggestions personnalisées pour le déjeuner ou le dîner.",
        "input_schema": {
            "type": "object",
            "properties": {
                "meal_type": {
                    "type": "string",
                    "enum": ["lunch", "dinner"]
                }
            },
            "required": ["meal_type"]
        }
    },
    {
        "name": "get_weekly_plan",
        "description": "Construire un menu familial pour les sept prochains jours.",
        "input_schema": {
            "type": "object",
            "properties": {},
            "required": []
        }
    },
    {
        "name": "list_dishes",
        "description": "Lister les plats actifs enregistrés dans le catalogue familial.",
        "input_schema": {
            "type": "object",
            "properties": {},
            "required": []
        }
    },
    {
        "name": "add_dish",
        "description": "Ajouter ou actualiser un plat dans le catalogue familial.",
        "input_schema": {
            "type": "object",
            "properties": {
                "name": {"type": "string", "description": "Nom du plat"},
                "category": {
                    "type": "string",
                    "description": "Catégorie courte, par exemple plat_complet, attieke, riz_sauce, plat_rapide"
                },
                "cuisine": {
                    "type": "string",
                    "description": "Origine ou style culinaire, par exemple ivorian, west_african, international"
                },
                "meal_types": {
                    "type": "array",
                    "items": {
                        "type": "string",
                        "enum": ["lunch", "dinner"]
                    }
                },
                "rice_based": {"type": "boolean"},
                "frequency": {
                    "type": "string",
                    "enum": ["regular", "occasional"]
                },
                "preferred_by": {
                    "type": "string",
                    "enum": ["family", "husband", "wife"]
                },
                "description": {"type": ["string", "null"]}
            },
            "required": ["name"]
        }
    },
    {
        "name": "record_meal",
        "description": "Enregistrer un plat qui a réellement été mangé.",
        "input_schema": {
            "type": "object",
            "properties": {
                "dish_name": {"type": "string"},
                "meal_type": {
                    "type": "string",
                    "enum": ["lunch", "dinner"]
                },
                "meal_date": {
                    "type": "string",
                    "description": "Date ISO YYYY-MM-DD ; omettre pour aujourd'hui"
                },
                "feedback": {
                    "type": "string",
                    "enum": ["loved", "liked", "disliked"]
                },
                "notes": {"type": "string"},
                "recorded_by": {"type": "string"}
            },
            "required": ["dish_name", "meal_type"]
        }
    },
    {
        "name": "record_latest_feedback",
        "description": "Enregistrer l'appréciation du dernier repas de l'historique, uniquement si le contexte le confirme.",
        "input_schema": {
            "type": "object",
            "properties": {
                "feedback": {
                    "type": "string",
                    "enum": ["loved", "liked", "disliked"]
                }
            },
            "required": ["feedback"]
        }
    },
    {
        "name": "get_meal_history",
        "description": "Consulter les derniers repas réellement enregistrés.",
        "input_schema": {
            "type": "object",
            "properties": {
                "limit": {
                    "type": "integer",
                    "minimum": 1,
                    "maximum": 30
                }
            },
            "required": []
        }
    }
]


def generate_reply(message: str) -> str:
    """Generate a French reply, executing approved application tools when needed."""
    if not settings.anthropic_api_key:
        return (
            "Bonjour ! 😊 Je suis Notre Cuisine. Pour activer mon intelligence artificielle "
            "et mes fonctions (suggestions, catalogue et historique), ajoutez ANTHROPIC_API_KEY "
            "dans votre fichier .env."
        )

    from anthropic import Anthropic

    client = Anthropic(api_key=settings.anthropic_api_key)
    messages = [{"role": "user", "content": message}]

    # Limit tool cycles to avoid an endless tool-calling loop.
    for _ in range(8):
        response = client.messages.create(
            model=settings.anthropic_model,
            max_tokens=settings.anthropic_max_tokens,
            system=SYSTEM_PROMPT,
            tools=TOOLS,
            messages=messages,
        )

        tool_uses = [
            block for block in response.content
            if getattr(block, "type", None) == "tool_use"
        ]

        if response.stop_reason != "tool_use" or not tool_uses:
            text_blocks = [
                block.text for block in response.content
                if getattr(block, "type", None) == "text"
            ]
            return "\n".join(text_blocks).strip() or (
                "Je n'ai pas réussi à formuler une réponse. Pouvez-vous reformuler ?"
            )

        # Preserve Claude's tool-use response in the conversation.
        messages.append({
            "role": "assistant",
            "content": response.content
        })

        tool_results = []

        for tool_use in tool_uses:
            try:
                result = execute_assistant_tool(
                    tool_use.name,
                    tool_use.input
                )
            except Exception:
                logger.exception(
                    "Échec de l'outil Anthropic %s",
                    tool_use.name
                )
                result = {
                    "ok": False,
                    "message": "Une erreur technique est survenue pendant cette opération."
                }

            tool_results.append({
                "type": "tool_result",
                "tool_use_id": tool_use.id,
                "content": json.dumps(
                    result,
                    ensure_ascii=False,
                    default=str
                ),
                "is_error": not result.get("ok", False),
            })

        messages.append({
            "role": "user",
            "content": tool_results
        })

    logger.error(
        "Anthropic a dépassé la limite de cycles d'outils pour un message."
    )
    return "Je rencontre un problème en traitant cette demande. Pouvez-vous réessayer ?"
