# Carnet d'entretien auto

API REST pour suivre l'entretien d'un véhicule : on enregistre l'historique des interventions, et l'API calcule les entretiens à faire selon les règles du constructeur, en kilomètres ou en temps.

## Pourquoi ce projet

En tant qu'ancien mécanicien, je connais la valeur d'un carnet d'entretien bien tenu : savoir quand la prochaine révision tombe, sans fouiller dans ses factures ni appeler son garage. Ce projet est aussi mon terrain d'entraînement pour le backend Python moderne.

## Fonctionnalités

- Créer, lire, lister et supprimer des véhicules
- Ajouter des entretiens à l'historique d'un véhicule
- Mettre à jour le kilométrage
- Calculer les entretiens dus à la date du jour
- Données conservées dans une base SQLite
- 85 tests automatisés

## Endpoints

| Méthode | URL | Rôle | Réponse |
|---|---|---|---|
| `GET` | `/health` | Vérifie que l'API tourne | `200` |
| `POST` | `/vehicles` | Enregistre un véhicule | `201` |
| `GET` | `/vehicles` | Liste les véhicules | `200` |
| `GET` | `/vehicles/{id}` | Renvoie un véhicule et son historique | `200`, `404` |
| `POST` | `/vehicles/{id}/maintenances` | Ajoute un entretien | `201`, `404`, `422` |
| `PATCH` | `/vehicles/{id}/mileage` | Met à jour le kilométrage | `200`, `404`, `422` |
| `GET` | `/vehicles/{id}/due-maintenances` | Liste les entretiens à faire | `200`, `404` |
| `DELETE` | `/vehicles/{id}` | Supprime un véhicule et son historique | `204`, `404` |

La documentation interactive est générée automatiquement sur `/docs`.

## Règles métier

- Chaque type d'entretien a une règle : une limite en km, une limite en mois, ou les deux (exemple : révision tous les 15 000 km ou 12 mois).
- Un entretien est dû quand les km parcourus **ou** le temps écoulé depuis le dernier entretien de ce type atteignent la limite. C'est le premier des deux qui compte.
- Si un entretien n'a jamais été fait, on compte depuis 0 km et la date de mise en circulation. Une voiture neuve n'est donc pas signalée trop tôt.
- Un entretien est refusé si ses km dépassent ceux du véhicule, si sa date est dans le futur, ou s'il est antérieur à la mise en circulation.
- Le kilométrage d'un véhicule ne peut que monter.

## Architecture

Le code est organisé en couches. Chaque couche ne connaît que celle du dessous :

```
api/            FastAPI : routes, schémas Pydantic, codes HTTP
  │
  ▼
repositories/   le stockage, derrière un contrat (Protocol)
  │               ├─ version en mémoire (tests)
  │               └─ version SQL (application)
  ▼
models.py       le métier : véhicules, entretiens, règles, calculs
                aucune dépendance à FastAPI, Pydantic ou SQLAlchemy
```

- **Le métier est indépendant du framework** : il se teste seul, et ne lit jamais l'horloge (la date du jour lui est fournie).
- **Le stockage est remplaçable** : l'API dépend du contrat, pas d'une base précise. Passer de la mémoire à SQL a demandé de changer une ligne.
- **Injection de dépendances** : le repository et la date du jour arrivent par `Depends`, et les tests les remplacent par `dependency_overrides`.
- **Les mêmes tests sur les deux stockages** : les tests de repository et d'API tournent sur la version mémoire et sur la version SQL.

## Stack technique

- **Python 3.15**, géré avec **uv**
- **FastAPI** et **Pydantic** pour l'API
- **SQLAlchemy 2** et **SQLite** pour la base de données
- **pytest** pour les tests
- **ruff** (format et règles) et **mypy** (types), lancés à chaque commit par **pre-commit**

## Installation

Prérequis : [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/skiimcdogg/carnet-entretien
cd carnet-entretien
uv sync
```

## Lancer l'API

```bash
uv run uvicorn carnet_entretien.api.main:app --reload
```

Puis ouvrir la documentation : <http://127.0.0.1:8000/docs>

La base `vehicles.db` est créée automatiquement au premier lancement.

## Lancer les tests et les vérifications

```bash
uv run pytest -v        # les tests
uv run ruff check       # les règles de code
uv run mypy src tests   # les types
```

## Prochaines étapes

- Comptes utilisateurs et authentification JWT : chacun ne voit que ses véhicules
- PostgreSQL avec Docker, et migrations avec Alembic
- Intégration continue avec GitHub Actions
- Déploiement en ligne