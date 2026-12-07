# Notre Cuisine – V1

Assistant culinaire familial en français, construit avec FastAPI, SQLAlchemy et PostgreSQL (SQLite par défaut pour le développement local).

## Fonctionnalités V1

- Profil du foyer et membres (mari / épouse).
- Catalogue de plats initialisé avec les plats communiqués.
- Suggestions distinctes pour déjeuner et dîner.
- Règle : éviter le riz au dîner lorsque suffisamment d'alternatives existent.
- Éviter les plats consommés au cours des trois derniers jours lorsque d'autres choix existent.
- Générer un plan indicatif sur sept jours, avec déjeuner et dîner et limitation des répétitions.
- Enregistrer les repas et les retours (`loved`, `liked`, `disliked`).
- Webhook WhatsApp Cloud API pour les messages texte.
- Réponses WhatsApp pour « Qu'est-ce qu'on mange ? », « Menu de la semaine » et « Liste des plats ».
- Réponse IA optionnelle via l'OpenAI Responses API ; mode de repli sans clé API.

## 1. Installation

Python 3.11 ou plus récent est recommandé.

```bash
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# macOS/Linux:
source .venv/bin/activate

pip install -e ".[dev]"
cp .env.example .env
```

Sur Windows PowerShell, remplacez `cp .env.example .env` par `Copy-Item .env.example .env`.

## 2. Initialiser la base et les données

```bash
python -m app.seed
```

SQLite est utilisé par défaut et crée `notre_cuisine.db` dans le dossier du projet.

Pour PostgreSQL, définissez par exemple :

```env
DATABASE_URL=postgresql+psycopg://user:password@localhost:5432/notre_cuisine
```

Puis installez le pilote : `pip install psycopg[binary]`.

## 3. Lancer l'API

```bash
uvicorn app.main:app --reload
```

- API : http://127.0.0.1:8000
- Documentation interactive : http://127.0.0.1:8000/docs
- Santé : http://127.0.0.1:8000/health

## 4. Tester les endpoints

Lister les plats :

```bash
curl http://127.0.0.1:8000/api/v1/dishes
```

Suggestions déjeuner :

```bash
curl http://127.0.0.1:8000/api/v1/suggestions/lunch
```

Suggestions dîner :

```bash
curl http://127.0.0.1:8000/api/v1/suggestions/dinner
```

Ajouter un plat :

```bash
curl -X POST http://127.0.0.1:8000/api/v1/dishes \
  -H "Content-Type: application/json" \
  -d '{"name":"Sauce feuille","category":"riz_sauce","cuisine":"ivorian","meal_types":["lunch"],"rice_based":true}'
```

Enregistrer un repas :

```bash
curl -X POST http://127.0.0.1:8000/api/v1/meal-history \
  -H "Content-Type: application/json" \
  -d '{"dish_id":1,"meal_type":"lunch","feedback":"loved","recorded_by":"wife"}'
```

## 5. Configuration IA

Ajoutez une clé API dans `.env` :

```env
OPENAI_API_KEY=your_key_here
OPENAI_MODEL=gpt-5-mini
```

La clé API est distincte d'un abonnement ChatGPT. Ne la partagez pas et ne la commitez jamais dans Git.

## 6. Configuration WhatsApp

Créez une application Meta avec WhatsApp Cloud API, puis configurez dans `.env` :

```env
WHATSAPP_ACCESS_TOKEN=...
WHATSAPP_PHONE_NUMBER_ID=...
WHATSAPP_VERIFY_TOKEN=une_valeur_secrete_longue
WHATSAPP_APP_SECRET=...
ALLOWED_WHATSAPP_NUMBERS=14165550123,14165550456
```

Exposez l'application via une URL HTTPS publique (par exemple avec un tunnel pendant le développement), puis configurez le webhook :

`https://VOTRE-DOMAINE/webhooks/whatsapp`

Abonnez le webhook au champ `messages`. Utilisez le même `WHATSAPP_VERIFY_TOKEN` dans Meta et dans `.env`.

Avant toute utilisation réelle, configurez `WHATSAPP_APP_SECRET`, les numéros autorisés et HTTPS. Le mode développement accepte les webhooks sans signature uniquement pour faciliter les essais locaux.

Note : ce premier adaptateur traite les messages texte uniquement. Les événements sont acquittés rapidement ; une file de tâches persistante et une déduplication des événements seront ajoutées avant une utilisation plus robuste.

## 7. Tests

```bash
pytest
```

## Structure

```text
app/
  api/routes/       # Endpoints HTTP et webhook WhatsApp
  core/             # Configuration
  db/               # Modèles et session SQLAlchemy
  integrations/     # Adaptateurs externes (WhatsApp)
  services/         # Catalogue, recommandations, IA
  main.py           # Application FastAPI
  seed.py           # Données initiales du foyer
tests/              # Tests automatisés
```

## Limites connues de V1

- Les commandes WhatsApp de suggestions, menu hebdomadaire et catalogue sont déterministes. Les messages libres utilisent l'IA si une clé est configurée. L'ajout conversationnel de plats et les retours en langage naturel seront ajoutés ensuite.
- La liste de courses, la gestion détaillée des ingrédients et les outils IA connectés à la base sont prévus pour V1.1.
- Le catalogue initial contient une entrée provisoire « Riz avec sauce (à préciser) » : ajoutez chaque sauce séparément à mesure que la famille les communique.
- Les suggestions sont basées sur des règles simples et non sur un modèle nutritionnel.
