# API de présence scolaire

API REST en Python standard, avec SQLite.

## Démarrer

Dans PowerShell, depuis le dossier du projet :

```powershell
python app.py
```

Le serveur démarre sur `http://127.0.0.1:8000`. Swagger est disponible sur `http://127.0.0.1:8000/docs` et le contrat OpenAPI sur `http://127.0.0.1:8000/openapi.json`. Swagger charge son interface depuis Internet.

La base `school.db` est créée automatiquement dans le dossier courant.

## Routes

| Méthode | Route | Fonction |
| --- | --- | --- |
| `POST` | `/school` | Créer une école avec `{"name":"Nom"}` |
| `GET` | `/school/{id}` | Lire une école |
| `POST` | `/school/{id}/student` | Ajouter un étudiant avec son horaire sur 7 jours |
| `GET` | `/school/{id}/in` | Lister les étudiants présents maintenant |
| `GET` | `/school/{id}/out` | Lister les étudiants absents maintenant |

Pour créer un étudiant, envoyer `name`, `first_name` et `schedule`. L'horaire est une liste de sept objets `{ "day": "monday", "arrival": "08:30", "departure": "16:30" }`. Les noms de jours français sont aussi acceptés. Les heures sont au format `HH:MM`.

Les erreurs sont renvoyées en JSON avec un code HTTP adapté (`400` pour une entrée invalide, `404` pour une route ou une école inconnue).
