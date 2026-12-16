# Le projet, simplement

## Fichiers

- `app.py` contient toute l'application : serveur HTTP, validation, accès SQLite et calcul des présences.
- `docs/openapi.json` décrit les routes pour Swagger.
- `docs/index.html` affiche Swagger UI.
- `school.db` est créé au premier démarrage et contient les données.
- `START_TIME.txt` conserve l'heure de départ demandée pour le premier commit.

L'application n'utilise que Python et sa bibliothèque standard : aucune installation de dépendance n'est nécessaire.

## Lancer

Ouvrir PowerShell dans le dossier du projet et exécuter :

```powershell
python app.py
```

Puis ouvrir `http://127.0.0.1:8000/docs`. Dans Swagger, développer une route, cliquer sur **Try it out**, saisir les données, puis cliquer sur **Execute**. L'interface graphique est chargée depuis un CDN, donc elle nécessite Internet. La définition des routes reste disponible localement sur `/openapi.json`.

Arrêter le serveur avec `Ctrl+C`. Les données restent dans `school.db`.

## Fonctionnement

1. `app.py` reçoit une requête HTTP et lit son JSON.
2. Il vérifie les champs et horaires envoyés lors d'une création.
3. Il lit ou écrit les écoles et étudiants dans SQLite.
4. Pour `/in` et `/out`, il compare le jour et l'heure locaux avec l'horaire de chaque étudiant.
5. Il renvoie une réponse JSON. Un étudiant est présent de son heure d'arrivée incluse jusqu'à son heure de départ exclue.

## Exemple : créer une école

```powershell
Invoke-RestMethod -Method Post `
  -Uri 'http://127.0.0.1:8000/school' `
  -ContentType 'application/json' `
  -Body '{"name":"École Victor Hugo"}'
```

La réponse contient l'identifiant de l'école. Utiliser cet identifiant dans les routes d'ajout d'étudiant et de présence.
