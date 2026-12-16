# Guide complet du projet

Ce document explique l'organisation du code, le fonctionnement des routes REST et la façon de démarrer le serveur. Le guide de démarrage court et les exemples restent dans [README.md](README.md).

## 1. Objectif

L'application gère des écoles et leurs étudiants. Chaque étudiant possède un horaire hebdomadaire composé de sept jours, avec une heure d'arrivée et une heure de départ pour chacun. Les routes `/in` et `/out` comparent cet horaire au jour et à l'heure locaux du serveur.

Le projet utilise uniquement la bibliothèque standard de Python : serveur HTTP, JSON, expressions régulières et SQLite. Il n'y a pas de paquet à installer avec `pip`.

## 2. Organisation des fichiers

```text
projet/
├── README.md                 # Démarrage rapide et description des routes
├── README_PROJET.md          # Présent guide détaillé
├── START_TIME.txt            # Heure de démarrage inscrite pour le commit initial
├── .gitignore                # Fichiers locaux à ne pas versionner
└── school_api/
    ├── __init__.py           # Déclare le paquet Python school_api
    ├── __main__.py           # Point d'entrée de `python -m school_api`
    ├── server.py             # Routes HTTP, réponses JSON et démarrage du serveur
    ├── validation.py         # Validation des noms, jours et heures
    └── db.py                 # Schéma SQLite et opérations de persistance
```

### `school_api/__init__.py`

Marque le dossier comme paquet Python et expose sa version. Cela permet d'importer les modules avec `school_api.server` et de lancer le paquet avec `python -m school_api`.

### `school_api/__main__.py`

Appelle la fonction `main` du serveur. Ce fichier est nécessaire pour que la commande `python -m school_api` fonctionne.

### `school_api/server.py`

C'est la couche HTTP de l'application.

- `SchoolRequestHandler` traite les requêtes. `do_POST` reconnaît les deux routes de création. `do_GET` traite la consultation d'une école et les routes de présence.
- `create_school` lit le JSON, valide le nom, demande l'insertion au dépôt de données et renvoie `201 Created` avec l'identifiant et un en-tête `Location`.
- `create_student` vérifie d'abord que l'école existe, valide les champs et l'horaire, puis renvoie l'étudiant créé avec `201 Created`.
- Pour `/in` et `/out`, le serveur prend `datetime.now().astimezone()`, choisit le jour courant, puis classe chaque étudiant selon son horaire. L'heure d'arrivée est incluse; l'heure de départ est exclue.
- `read_json` lit le corps HTTP en UTF-8 et refuse les corps vides, trop grands ou mal formés.
- `send_json` centralise l'encodage JSON et les en-têtes HTTP. `send_error_json` garde le même format JSON pour les erreurs.
- `main` lit les variables de configuration et démarre `ThreadingHTTPServer`. Le serveur traite plusieurs connexions avec des threads. `Ctrl+C` l'arrête proprement.

### `school_api/validation.py`

Cette couche vérifie les données reçues avant leur enregistrement.

- `DAYS` définit les jours dans l'ordre attendu par `datetime.weekday()`; `DAY_ALIASES` convertit les noms français en anglais.
- `required_text` exige un texte non vide pour le nom de l'école et les nom/prénom de l'étudiant.
- `parse_student` exige un objet JSON avec `name`, `first_name` et exactement sept entrées de planning. Chaque jour doit apparaître une seule fois.
- `parse_time` accepte le format 24 heures `HH:MM` uniquement.
- `ValidationError` distingue les erreurs de saisie et permet au serveur de répondre avec `400 Bad Request`.

### `school_api/db.py`

Cette couche conserve les données après l'arrêt du serveur.

- `Repository` ouvre le fichier SQLite et crée les tables si elles n'existent pas.
- La table `schools` conserve l'identifiant et le nom de chaque école.
- La table `students` conserve l'identifiant, l'école associée, le nom, le prénom et l'horaire JSON. La clé étrangère empêche d'associer un étudiant à une école inexistante.
- `create_school`, `create_student`, `get_school`, `school_exists` et `students_for_school` effectuent les opérations utilisées par les routes HTTP.
- Les requêtes SQL utilisent des paramètres (`?`) pour transmettre les valeurs séparément de la requête.

La structure relationnelle stocke l'horaire comme JSON dans la colonne `schedule`. Chaque connexion active les clés étrangères SQLite.

### `.gitignore` et `START_TIME.txt`

`.gitignore` écarte notamment les caches Python, l'environnement virtuel et le fichier de base locale. `START_TIME.txt` conserve l'heure exacte portée par le commit initial demandé dans l'énoncé.

## 3. Lancer le serveur

Ouvrir PowerShell dans le dossier du projet, puis vérifier que Python est disponible :

```powershell
python --version
```

Lancer ensuite l'application depuis la racine du dépôt :

```powershell
python -m school_api
```

Un message confirme l'adresse d'écoute :

```text
School API listening on http://127.0.0.1:8000
```

Laisser cette fenêtre ouverte pendant les requêtes. Pour arrêter le serveur, faire `Ctrl+C`. Le fichier `school.db` est créé dans le répertoire courant au premier démarrage et les données restent disponibles aux démarrages suivants.

### Modifier adresse, port ou base

Ces exemples PowerShell configurent l'environnement pour la fenêtre courante :

```powershell
$env:SCHOOL_API_HOST = '127.0.0.1'
$env:SCHOOL_API_PORT = '8001'
$env:SCHOOL_DB_PATH = '.\donnees-ecole.db'
python -m school_api
```

Par défaut, le serveur écoute seulement sur `127.0.0.1`, donc il est accessible depuis la machine locale. Il n'écoute pas sur le réseau local à moins de changer `SCHOOL_API_HOST`.

## 4. Utiliser l'API

Les routes de création attendent un en-tête `Content-Type: application/json`. Toutes les réponses de l'application sont en JSON UTF-8.

### Créer une école

```powershell
$school = Invoke-RestMethod -Method Post `
  -Uri 'http://127.0.0.1:8000/school' `
  -ContentType 'application/json' `
  -Body '{"name":"École Victor Hugo"}'

$school
```

Exemple de réponse :

```json
{"id":1,"name":"École Victor Hugo"}
```

L'identifiant renvoyé est ensuite utilisé dans les autres routes. Pour relire cette ressource :

```powershell
Invoke-RestMethod -Method Get -Uri "http://127.0.0.1:8000/school/$($school.id)"
```

### Ajouter un étudiant

Préparer les sept jours, même si les horaires ne sont pas identiques tous les jours :

```powershell
$studentBody = @{
  name = 'Dupont'
  first_name = 'Alice'
  schedule = @(
    @{ day = 'monday';    arrival = '08:30'; departure = '16:30' },
    @{ day = 'tuesday';   arrival = '08:30'; departure = '16:30' },
    @{ day = 'wednesday'; arrival = '08:30'; departure = '12:00' },
    @{ day = 'thursday';  arrival = '08:30'; departure = '16:30' },
    @{ day = 'friday';    arrival = '08:30'; departure = '16:30' },
    @{ day = 'saturday';  arrival = '08:30'; departure = '12:00' },
    @{ day = 'sunday';    arrival = '08:30'; departure = '12:00' }
  )
} | ConvertTo-Json -Depth 5

$student = Invoke-RestMethod -Method Post `
  -Uri "http://127.0.0.1:8000/school/$($school.id)/student" `
  -ContentType 'application/json' `
  -Body $studentBody

$student
```

Les jours français sont également acceptés. Les heures doivent être au format `HH:MM`; le départ doit être plus tard que l'arrivée. L'application n'interprète pas les heures de nuit, les jours fériés, les vacances ou les exceptions ponctuelles.

### Consulter les étudiants présents et absents

```powershell
$schoolId = $school.id
Invoke-RestMethod -Method Get -Uri "http://127.0.0.1:8000/school/$schoolId/in"
Invoke-RestMethod -Method Get -Uri "http://127.0.0.1:8000/school/$schoolId/out"
```

Les deux routes renvoient `school_id`, `count`, `students` et `as_of`. `count` donne la taille de la liste. `as_of` indique l'instant local pris comme référence. Un étudiant est présent lorsque `arrivée <= heure courante < départ`; il est absent avant l'arrivée et à partir de son heure de départ.

## 5. Routes et codes de réponse

| Méthode | Route | Fonction | Réponse habituelle |
| --- | --- | --- | --- |
| `POST` | `/school` | Créer une école | `201 Created` |
| `GET` | `/school/{school_id}` | Lire une école | `200 OK` |
| `POST` | `/school/{school_id}/student` | Ajouter un étudiant | `201 Created` |
| `GET` | `/school/{school_id}/in` | Lister les étudiants présents | `200 OK` |
| `GET` | `/school/{school_id}/out` | Lister les étudiants absents | `200 OK` |

Les erreurs de validation répondent `400 Bad Request`, les ressources ou routes inconnues `404 Not Found`. Le corps est par exemple `{"error":"'schedule' must contain exactly 7 day entries"}`.

## 6. Flux d'une requête

```text
Client HTTP
   │ requête JSON ou consultation
   ▼
server.py : route, lecture de l'heure et réponse HTTP
   ├── validation.py : validation des champs de création
   └── db.py : lecture ou écriture SQLite
                 │
                 ▼
              school.db
```

La séparation garde les responsabilités distinctes : le serveur comprend HTTP, le module de validation comprend le format des données, et le dépôt gère le stockage.
