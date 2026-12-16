# API REST de gestion des présences scolaires

API JSON en Python standard, avec persistance SQLite. Elle ne nécessite aucune dépendance externe.

## Démarrer

Depuis la racine du dépôt, avec Python 3.8 ou plus récent :

```powershell
python -m school_api
```

Le serveur écoute sur `http://127.0.0.1:8000`. Les variables `SCHOOL_API_HOST` et `SCHOOL_API_PORT` permettent de changer l'adresse et le port. La base `school.db` est créée dans le répertoire courant. `SCHOOL_DB_PATH` permet de choisir un autre fichier.

La documentation interactive Swagger est disponible sur `http://127.0.0.1:8000/docs`; le contrat OpenAPI est sur `http://127.0.0.1:8000/openapi.json`. Swagger UI est chargé depuis un CDN, donc son affichage nécessite un accès Internet dans le navigateur.

Toutes les requêtes de création utilisent `Content-Type: application/json`. Les réponses sont en JSON UTF-8. Les erreurs utilisent la forme `{"error":"..."}`.

## Routes

### `POST /school`

Crée une école. Réponse `201 Created` :

```json
{"name":"École Victor Hugo"}
```

La réponse contient l'identifiant généré : `{"id":1,"name":"École Victor Hugo"}`.
`GET /school/{school_id}` permet de retrouver cette ressource.

### `POST /school/{school_id}/student`

Crée un étudiant avec son horaire hebdomadaire complet. Chaque jour doit apparaître une seule fois. Les jours anglais (`monday`…`sunday`) ou français (`lundi`…`dimanche`) sont acceptés. Les heures suivent le format 24 heures `HH:MM` et le départ doit être après l'arrivée.

```json
{
  "name": "Dupont",
  "first_name": "Alice",
  "schedule": [
    {"day":"monday", "arrival":"08:30", "departure":"16:30"},
    {"day":"tuesday", "arrival":"08:30", "departure":"16:30"},
    {"day":"wednesday", "arrival":"08:30", "departure":"12:00"},
    {"day":"thursday", "arrival":"08:30", "departure":"16:30"},
    {"day":"friday", "arrival":"08:30", "departure":"16:30"},
    {"day":"saturday", "arrival":"08:30", "departure":"12:00"},
    {"day":"sunday", "arrival":"08:30", "departure":"12:00"}
  ]
}
```

La réponse `201 Created` renvoie l'étudiant, son identifiant et son horaire. Une école inconnue donne `404 Not Found`; une donnée invalide donne `400 Bad Request`.

### `GET /school/{school_id}/in` et `GET /school/{school_id}/out`

Le serveur prend l'heure locale au moment de la requête et le jour de la semaine correspondant. Un étudiant est **à l'école** si l'heure est supérieure ou égale à son arrivée et strictement antérieure à son départ. Il est donc absent avant l'arrivée et à partir de l'heure de départ. Le même créneau est appliqué chaque semaine; aucun calendrier de vacances ou d'exceptions n'est géré.

Exemple de réponse :

```json
{
  "school_id": 1,
  "count": 1,
  "students": [{"id":1,"name":"Dupont","first_name":"Alice","schedule":{}}],
  "as_of": "2026-12-16T10:15:00+01:00"
}
```

`count` correspond au nombre d'éléments dans `students`. `as_of` indique l'heure locale retenue pour le calcul. Une école inexistante donne `404 Not Found`.

## Exemple avec PowerShell

```powershell
$school = Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/school `
  -ContentType 'application/json' -Body '{"name":"École Victor Hugo"}'
Invoke-RestMethod -Method Get -Uri "http://127.0.0.1:8000/school/$($school.id)/in"
```
