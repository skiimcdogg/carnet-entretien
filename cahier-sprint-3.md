# Carnet d'entretien auto : Sprint 3, sécurité et industrialisation

> Ce document décrit **ce que l'application doit faire**, pas **comment** la coder.
> Les noms des fichiers, classes, fonctions et variables, c'est **toi** qui les choisis.
> Les **URL** de l'API font partie du besoin.
>
> Prérequis : Sprint 2 terminé (8 endpoints, base SQLite, repositories, 85 tests).

---

## 1. Le besoin en une phrase

Aujourd'hui, n'importe qui peut lire, modifier ou supprimer **n'importe quel** véhicule. Le but du Sprint 3 : que **chacun ne voie que ses véhicules**, et que le projet tourne comme en entreprise, avec une vraie base, des migrations et une vérification automatique à chaque push.

## 2. L'histoire

Paul et Julie utilisent tous les deux l'application.
Paul ne doit jamais voir, ni modifier, ni supprimer la Clio de Julie. Il ne doit même pas pouvoir deviner qu'elle existe.
Et quand le développeur pousse du code sur GitHub, les tests doivent tourner tout seuls : si quelque chose casse, il le sait avant tout le monde.

## 3. Le vocabulaire

| Mot | Ce que ça veut dire, simplement |
|---|---|
| **Authentification** | Prouver **qui on est** : « je suis Paul ». |
| **Autorisation** | Vérifier **ce qu'on a le droit de faire** : « Paul peut modifier ce véhicule ». |
| **Hachage** | Transformer un mot de passe en une empreinte impossible à retourner. On ne stocke **jamais** le mot de passe lui-même. |
| **JWT** | Un jeton signé que l'API donne à la connexion. L'app le renvoie à chaque requête pour prouver qui elle est. Comme un bracelet de festival : on le montre, on ne redonne pas sa pièce d'identité. |
| **Variable d'environnement** | Un réglage donné au programme de l'extérieur (adresse de la base, clé secrète), au lieu de l'écrire dans le code. |
| **Conteneur (Docker)** | Un programme emballé avec tout ce dont il a besoin, qui démarre pareil sur n'importe quelle machine. |
| **Migration** | Un script qui fait évoluer la structure de la base (ajouter une colonne, une table) sans perdre les données. |
| **CI** (intégration continue) | Un robot qui lance les vérifications à chaque push. |

## 4. L'architecture : ce qui s'ajoute

```
┌──────────────────────────┐
│ API                      │  + routes /auth, jeton exigé sur /vehicles
├──────────────────────────┤
│ Métier                   │  + l'utilisateur
├──────────────────────────┤
│ Repositories             │  + repository des utilisateurs
├──────────────────────────┤
│ Base                     │  SQLite → PostgreSQL, dans Docker
│                          │  create_all → migrations Alembic
└──────────────────────────┘
```

**La règle d'or ne change pas :** le métier ne connaît ni FastAPI, ni SQLAlchemy, ni le JWT. Le jeton est une affaire d'**API**.

## 5. Les endpoints

### Nouveaux

| # | Méthode | URL | Ce que ça fait | Réponse si OK |
|---|---|---|---|---|
| U1 | `POST` | `/auth/register` | Crée un compte (e-mail + mot de passe) | `201` + l'utilisateur, **sans** mot de passe |
| U2 | `POST` | `/auth/login` | Vérifie e-mail et mot de passe, renvoie un jeton | `200` + le jeton |
| U3 | `GET` | `/auth/me` | Renvoie l'utilisateur connecté | `200` |
| E9 | `DELETE` | `/vehicles/{id}/maintenances/{maintenance_id}` | Supprime un entretien saisi par erreur | `204` |

### Modifiés

Tous les endpoints `/vehicles` (E2 à E9) **exigent un jeton**, et n'agissent que sur les véhicules de l'utilisateur connecté.
`/health` reste ouvert à tous.

## 6. Les règles

### Comptes
- **S1.** Un e-mail ne peut servir qu'à **un seul** compte → `409` sinon.
- **S2.** Le mot de passe fait au moins **12 caractères** → `422` sinon.
- **S3.** Le mot de passe est **haché** avant d'être enregistré. Il n'apparaît **jamais** en clair : ni dans la base, ni dans une réponse, ni dans les journaux.
- **S4.** Une connexion ratée répond toujours le **même message**, que l'e-mail existe ou non → `401`. Sinon, on pourrait deviner quels e-mails ont un compte.

### Jetons
- **S5.** Un jeton expire après un temps donné (par exemple 30 minutes).
- **S6.** Sans jeton, avec un jeton faux, expiré ou modifié → `401`.
- **S7.** La clé qui signe les jetons est un **secret** : jamais dans le code, jamais sur GitHub.

### Propriété
- **S8.** Un véhicule appartient à l'utilisateur qui l'a créé.
- **S9.** La liste des véhicules ne contient **que** ceux de l'utilisateur connecté.
- **S10.** Un utilisateur qui demande le véhicule d'un autre reçoit **`404`**, pas `403`. Un `403` avouerait que le véhicule existe.

### Entretiens
- **S11.** Un entretien a maintenant un **identifiant**, pour pouvoir être supprimé seul. Il apparaît dans l'historique renvoyé par l'API.

### Industrialisation
- **S12.** L'adresse de la base et la clé secrète viennent de **variables d'environnement**.
- **S13.** Une seule commande démarre l'API **et** PostgreSQL.
- **S14.** La structure de la base n'est plus créée par `create_all`, mais par des **migrations**.
- **S15.** À chaque push, ruff, mypy et les tests tournent sur GitHub. Le README affiche un badge du résultat.

## 7. Exemples (ce seront tes tests)

### Comptes et jetons

| # | Demande | Réponse attendue |
|---|---|---|
| A1 | `POST /auth/register` avec un e-mail et un mot de passe valides | `201`, pas de mot de passe dans la réponse |
| A2 | Le même e-mail une deuxième fois | `409` |
| A3 | Un mot de passe de 5 caractères | `422` |
| A4 | Un e-mail mal formé | `422` |
| A5 | `POST /auth/login` avec les bons identifiants | `200`, un jeton |
| A6 | Le bon e-mail, un mauvais mot de passe | `401` |
| A7 | Un e-mail inconnu | `401`, **le même message** qu'en A6 |
| A8 | `GET /auth/me` avec le jeton | `200`, le bon e-mail |
| A9 | `GET /vehicles` sans jeton | `401` |
| A10 | `GET /vehicles` avec un jeton modifié à la main | `401` |
| A11 | `GET /vehicles` avec un jeton expiré | `401` |

### Propriété

| # | Demande | Réponse attendue |
|---|---|---|
| P1 | Paul crée un véhicule, puis le lit | `200` |
| P2 | Julie lit le véhicule de Paul | `404` |
| P3 | Julie modifie le kilométrage, ajoute un entretien, ou supprime le véhicule de Paul | `404` à chaque fois, et rien n'a changé pour Paul |
| P4 | Paul et Julie ont chacun 2 véhicules, Paul liste les siens | exactement ses 2 véhicules |

### Entretiens

| # | Demande | Réponse attendue |
|---|---|---|
| M1 | Paul supprime un de ses entretiens | `204`, il n'est plus dans l'historique, les autres sont toujours là |
| M2 | Un identifiant d'entretien inconnu | `404` |
| M3 | Julie supprime un entretien d'un véhicule de Paul | `404` |

### Vérification de bout en bout (à la main)

| # | Action | Résultat attendu |
|---|---|---|
| D1 | `docker compose up` | l'API et PostgreSQL démarrent, `/health` répond |
| D2 | Créer un compte, un véhicule, arrêter et relancer les conteneurs | les données sont toujours là |
| D3 | Pousser un commit qui casse un test | la CI GitHub passe au rouge |

## 8. Hors périmètre (pour ce sprint)

- **Déconnexion et révocation des jetons** : un jeton reste valable jusqu'à son expiration. Révoquer un jeton demande une liste noire, à voir plus tard.
- **Mot de passe oublié, confirmation par e-mail** : demande l'envoi d'e-mails (Sprint 5).
- **Rôles** (administrateur…) : un seul type d'utilisateur.
- **Partage d'un véhicule entre plusieurs comptes.**
- **Déploiement en ligne** : Sprint 4.

---

# Exercices, étape par étape

Même méthode : **dans l'ordre**, logique en **français** avant le code, tests **verts** avant de passer à la suite.

### Étape 0 : la dette du Sprint 2
- La vérification de la mise en circulation lit encore `date.today()` dans le métier. Elle doit recevoir la date du jour, comme `add_maintenance`.
- ✅ **Réussi si :** le métier ne contient plus aucun `date.today()`.

### Étape 1 : la CI GitHub Actions
- Un workflow qui installe uv, puis lance ruff, mypy et pytest à chaque push et à chaque pull request.
- Ajoute le badge au README.
- 💪 *Ton terrain : tu l'as déjà fait en mission.* On le fait en premier pour que chaque étape suivante soit vérifiée automatiquement.
- ✅ **Réussi si :** D3.

### Étape 2 : la configuration
- Les réglages (adresse de la base, clé secrète, durée des jetons) viennent de variables d'environnement, avec des valeurs par défaut pour le développement.
- Un fichier `.env.example` montre les variables attendues. Le vrai `.env` est dans le `.gitignore`.
- 💡 Cherche **pydantic-settings**.
- ❓ *Question :* pourquoi la clé secrète ne doit-elle **pas** avoir de valeur par défaut en production ?

### Étape 3 : PostgreSQL avec Docker
- Un `docker-compose.yml` avec deux services : PostgreSQL et l'API.
- Un `Dockerfile` pour l'API, qui utilise uv.
- L'API se connecte à PostgreSQL grâce à la variable d'environnement de l'étape 2.
- ❓ *Question :* tes tests doivent-ils avoir besoin de Docker pour tourner ? Regarde ce que font tes fixtures aujourd'hui.
- ✅ **Réussi si :** D1 et D2.

### Étape 4 : les migrations avec Alembic
- Initialise Alembic, et génère une première migration à partir de tes tables.
- Supprime le `create_all` du `lifespan`.
- ❓ *Question :* tes tests créent leurs tables avec `create_all`. Faut-il changer ça ?
- ✅ **Réussi si :** une base vide, après `alembic upgrade head`, contient tes deux tables.

### Étape 5 : l'utilisateur
- Le **métier** : un utilisateur (identifiant, e-mail). Le hachage n'est pas une règle métier : où le ranges-tu ?
- Le **repository** des utilisateurs : contrat, version mémoire, version SQL, comme pour les véhicules. Il faut pouvoir retrouver un utilisateur par son e-mail.
- Une migration pour la nouvelle table.
- 🧪 **Tests :** les tests de repository sur les deux versions.

### Étape 6 : l'inscription
- Implémente **U1**, avec le hachage du mot de passe (S3).
- 💡 La doc de FastAPI utilise **pwdlib** avec l'algorithme **Argon2**.
- ❓ *Question :* le schéma de **sortie** de l'utilisateur doit-il hériter du schéma d'**entrée**, comme pour le véhicule ? Pense au mot de passe.
- 🧪 **Tests :** A1 à A4.

### Étape 7 : la connexion et le jeton
- Implémente **U2** et **U3**.
- Une **dépendance** qui lit le jeton, le vérifie et fournit l'utilisateur connecté. Tu connais déjà `Depends`.
- 💡 La doc de FastAPI utilise **PyJWT**, et `OAuth2PasswordBearer` pour lire le jeton. Le bouton « Authorize » apparaîtra tout seul dans `/docs`.
- ❓ *Question :* comment tester un jeton **expiré** sans attendre 30 minutes ? Pense à ce que tu as fait pour la date du jour.
- 🧪 **Tests :** A5 à A11.

### Étape 8 : chacun ses véhicules
- Un véhicule a maintenant un propriétaire (S8).
- ❓ *La question de conception du sprint :* le propriétaire est-il une information **métier** (un champ du `Vehicle`), ou une information de **stockage** (comme l'identifiant du véhicule, que le métier ne connaît pas) ? Les deux se défendent. Écris tes arguments avant de choisir.
- Le contrat du repository évolue : lister et retrouver **pour un utilisateur donné**.
- Tous les endpoints `/vehicles` reçoivent l'utilisateur connecté.
- 💡 Dans tes tests d'API, une fixture qui crée un utilisateur et renvoie un client déjà connecté t'évitera de répéter l'inscription et la connexion partout.
- 🧪 **Tests :** P1 à P4, et tes tests du Sprint 2 doivent tous repasser, avec un utilisateur connecté.

### Étape 9 : supprimer un entretien
- Un entretien reçoit un identifiant (S11). Le schéma d'entretien se sépare donc en entrée (sans id) et sortie (avec id), comme on l'avait anticipé.
- Implémente **E9**.
- 🧪 **Tests :** M1 à M3.

### Étape 10 : relecture et publication
- Ruff, mypy, tests verts, CI verte.
- README : comment créer un compte et utiliser le jeton, comment lancer avec Docker.
- Commit propre, puis push.

### Bonus
- Limiter le nombre de tentatives de connexion, contre les attaques par force brute.
- Un jeton de rafraîchissement, pour ne pas se reconnecter toutes les 30 minutes.
- Lancer les tests de la CI sur un vrai PostgreSQL (un « service » GitHub Actions).

---

## Rappels utiles

- Codes à retenir : `401` = « je ne sais pas qui tu es » · `403` = « je sais qui tu es, mais c'est interdit » · `404` = « introuvable » (et c'est ce qu'on répond pour le véhicule d'un autre) · `409` = « conflit », la ressource existe déjà.
- Un mot de passe ne se **déchiffre** pas : on hache celui qu'on reçoit, et on compare les empreintes.
- Un secret qui a été poussé sur GitHub une fois est considéré comme **compromis**, même si on le supprime ensuite : il faut en générer un nouveau.