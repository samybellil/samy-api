# School Attendance API

API REST Python avec FastAPI et SQLite.

## Installation et démarrage

Depuis la racine du dépôt :

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn school_api.main:app --reload
```

Ouvrir ensuite **http://127.0.0.1:8000/docs** pour utiliser Swagger. FastAPI génère cette documentation et le contrat OpenAPI automatiquement.

La base `school.db` est créée automatiquement dans le dossier courant. `SCHOOL_DB_PATH` permet de choisir un autre fichier. Pour modifier l'adresse ou le port, passer `--host` et `--port` à Uvicorn, par exemple `uvicorn school_api.main:app --reload --host 127.0.0.1 --port 8001`.

## Routes

| Méthode | Route | Description |
| --- | --- | --- |
| `POST` | `/school` | Créer une école avec son nom |
| `GET` | `/school/{school_id}` | Consulter une école |
| `POST` | `/school/{school_id}/student` | Ajouter un étudiant et son horaire sur 7 jours |
| `GET` | `/school/{school_id}/in` | Lister les étudiants présents maintenant |
| `GET` | `/school/{school_id}/out` | Lister les étudiants absents maintenant |

Le corps de création d'un étudiant contient `name`, `first_name` et `schedule`. `schedule` contient une entrée par jour, avec `arrival` et `departure` au format `HH:MM`. Les jours anglais et français sont acceptés.

Un étudiant est présent lorsque `arrival <= heure courante < departure`. Le serveur utilise son heure locale. Les erreurs de saisie renvoient `422`; une école inconnue renvoie `404`.
