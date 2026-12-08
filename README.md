# Notre Cuisine – V1

Assistant culinaire familial en français, construit avec FastAPI, SQLAlchemy, Anthropic Python SDK et la WhatsApp Agent API.

## Fonctionnalités

- Profil du foyer et catalogue initial de plats.
- Suggestions distinctes pour déjeuner et dîner.
- Règle : privilégier les repas sans riz au dîner.
- Historique des repas et planification hebdomadaire.
- Réponses IA avec Anthropic.
- Réception des messages par polling `GET /updates`.
- Envoi des réponses par `POST /messages`.
- Le curseur `next_offset` est sauvegardé localement dans `.whatsapp_agent_offset`.

## Installation

Python 3.11+ recommandé.

```bash
python -m venv .venv
# Windows PowerShell
.venv\Scripts\Activate.ps1
# macOS/Linux
source .venv/bin/activate

pip install -e ".[dev]"
Copy-Item .env.example .env
```

Sur macOS/Linux, utilisez `cp .env.example .env`.

## Configuration

Dans `.env`, renseignez votre clé Anthropic :

```env
ANTHROPIC_API_KEY=your_anthropic_api_key
ANTHROPIC_MODEL=claude-sonnet-4-5
```

Configurez ensuite le polling WhatsApp Agent :

```env
WHATSAPP_AGENT_BASE_URL=https://api.whatsapp.com/agent/v1/
WHATSAPP_AGENT_POLLING_ENABLED=true
WHATSAPP_AGENT_LIMIT=10
WHATSAPP_AGENT_TIMEOUT=30
```

Le client utilise le format de message WhatsApp Agent communiqué :
- `GET {BASE_URL}updates` avec `offset` (si présent), `limit` et `timeout`.
- `POST {BASE_URL}messages` avec `messaging_product`, `to`, `type` et `text.body`.

Aucun endpoint Meta Cloud API, webhook Meta, jeton Meta ou signature Meta n'est utilisé ici.

## Initialiser la base

```bash
python -m app.seed
```

SQLite est utilisé par défaut. Pour PostgreSQL, définissez `DATABASE_URL` et installez le pilote correspondant.

## Lancer

```bash
uvicorn app.main:app --reload
```

- API : http://127.0.0.1:8000
- Documentation : http://127.0.0.1:8000/docs
- Santé : http://127.0.0.1:8000/health

Le poller démarre automatiquement lorsque `WHATSAPP_AGENT_POLLING_ENABLED=true`.
Pour un déploiement avec plusieurs workers/instances, ne démarrez qu'un seul poller par compte WhatsApp afin d'éviter le traitement concurrent du même curseur.

## Remarque sur le curseur

Le `next_offset` est sauvegardé dans un fichier local. C'est suffisant pour le développement et un déploiement simple sur une instance persistante. Pour plusieurs instances ou un environnement de production, déplacez ce curseur dans PostgreSQL.
