# Organisation du code

```text
school_api/
├── main.py        # Crée l'application FastAPI et initialise SQLite
├── api.py         # Routes HTTP et codes de réponse
├── schemas.py     # Validation des entrées et formats JSON
├── services.py    # Règles métier, dont le calcul des présences
└── repository.py  # Requêtes et persistance SQLite
```

## Rôle de chaque fichier

- **`main.py`** assemble les composants et lance l'application. FastAPI expose automatiquement Swagger sur `/docs` et OpenAPI sur `/openapi.json`.
- **`api.py`** déclare les routes. Il reçoit des schémas validés, appelle le service, puis associe les erreurs métier aux réponses HTTP.
- **`schemas.py`** décrit les corps des requêtes et réponses. Pydantic valide les noms, les sept jours, les heures et leur ordre.
- **`services.py`** applique les règles : vérifier l'existence de l'école et répartir les étudiants selon leur horaire au moment de la requête.
- **`repository.py`** crée les tables et réalise les opérations SQLite. La base conserve les données entre les redémarrages.

## Flux d'une requête

```text
Client → api.py → services.py → repository.py → school.db
          schemas.py valide le JSON reçu
```

Cette séparation garde chaque fichier centré sur une responsabilité, sans ajouter de framework de stockage ou de couche de configuration inutile.

## Démarrer

Voir [README.md](README.md) pour les commandes d'installation et de lancement. Swagger permet ensuite d'essayer les routes depuis le navigateur.
