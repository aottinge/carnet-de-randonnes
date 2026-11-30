# 🥾 Carnet de randonnées des Vosges

Application web personnelle pour **importer mes traces GPX** et les **visualiser sur une carte**
avec leurs statistiques : distance, dénivelé, durée, altitude et profil altimétrique.

Projet réalisé dans le cadre de mon portfolio (BUT Informatique, S5).

**🌐 Démo en ligne : <https://aottinge.github.io/carnet-de-randonnes/#/>**

> Le front est hébergé sur GitHub Pages, l'API sur Render et la base sur Supabase.
> L'API gratuite se met en veille : le premier chargement peut prendre une cinquantaine de secondes.

> ⚠️ **Données de démonstration** : les fichiers du dossier [`donnees-demo/`](donnees-demo/)
> (autour des lacs de Gérardmer, Longemer et Retournemer) sont **fictifs**. Ce sont des boucles
> approximatives générées par un script : elles ne suivent pas les sentiers réels et ne doivent
> pas servir à préparer une vraie randonnée.

## Captures

| Liste des randonnées | Détail : carte et profil synchronisés |
|---|---|
| ![Liste des randonnées](docs/captures/liste.png) | ![Page d'une randonnée](docs/captures/detail.jpg) |

![Carte globale](docs/captures/carte-globale.jpg)

## Fonctionnalités

- **Import par glisser-déposer** d'un ou plusieurs fichiers `.gpx`. Le serveur parse le fichier,
  calcule les statistiques et enregistre la randonnée. Un fichier déjà importé est refusé.
- **Liste des randonnées** : nom, date, distance, dénivelé positif/négatif, durée, altitude maximale.
- **Page d'une randonnée** : tracé sur une carte OpenStreetMap et profil altimétrique.
  **Survoler le graphique place un point sur la carte.**
- **Carte globale** de toutes les randonnées. Chaque trace est cliquable.
- **Renommer** (édition sur place) et **supprimer** (avec confirmation) une randonnée.

## Installation et lancement

Prérequis : [Docker](https://docs.docker.com/get-docker/) avec Docker Compose.

```bash
git clone https://github.com/aottinge/carnet-de-randonnes.git carnet-randos
cd carnet-randos
docker compose up
```

Le premier lancement construit les images (quelques minutes). Ensuite :

| Service | Adresse |
|---|---|
| Application | <http://localhost:5173> |
| API + documentation Swagger | <http://localhost:8000/docs> |
| PostgreSQL / PostGIS | `localhost:5433` (utilisateur, mot de passe et base : `randos`) |

Pour essayer : glissez les fichiers de `donnees-demo/` dans la zone d'import de la page d'accueil.

### Commandes utiles

```bash
# Tests du backend (calculs, parsing GPX, API sur une base de test dédiée)
docker compose exec backend pytest

# Régénérer les fichiers GPX de démonstration (Python 3, sans dépendance)
python3 scripts/generer_donnees_demo.py

# Nouvelle migration après modification de app/models.py
docker compose exec backend alembic revision --autogenerate -m "description"

# Tout arrêter et effacer la base
docker compose down -v
```

## Architecture

```
navigateur ──► frontend (Vite :5173) ──/api──► backend (FastAPI :8000) ──► db (PostGIS :5432)
               Vue 3, Leaflet, Chart.js        gpxpy, calculs, SQLAlchemy    volume persistant
```

```
carnet-randos/
├── docker-compose.yml
├── backend/
│   ├── alembic/                    # migrations de la base
│   ├── app/
│   │   ├── main.py                 # application FastAPI
│   │   ├── models.py               # modèle ORM (GeoAlchemy2)
│   │   ├── schemas.py              # schémas Pydantic (entrées/sorties, Swagger)
│   │   ├── routers/randonnees.py   # routes REST
│   │   └── services/
│   │       ├── gpx_parser.py       # GPX → liste de points
│   │       └── calculs.py          # distance, lissage, dénivelé, durée, profil
│   └── tests/                      # pytest
├── frontend/src/
│   ├── api/randonnees.js           # tous les appels HTTP
│   ├── views/                      # pages : accueil, détail, carte globale
│   ├── components/                 # import, liste, carte, profil, titre modifiable
│   └── utils/                      # mise en forme, création des cartes Leaflet
├── donnees-demo/                   # GPX fictifs de démonstration
├── scripts/generer_donnees_demo.py
└── docs/captures/
```

### API REST

La documentation interactive (Swagger) est générée par FastAPI sur `/docs`.

| Méthode | Route | Rôle |
|---|---|---|
| `POST` | `/api/randonnees` | Importer un GPX (multipart, champ `fichier`). Codes : `201` créé, `409` déjà importé, `413` trop gros, `422` GPX invalide |
| `GET` | `/api/randonnees` | Liste avec statistiques, sans le tracé |
| `GET` | `/api/randonnees/{id}` | Détail avec le tracé GeoJSON |
| `GET` | `/api/randonnees/{id}/profil` | Profil altimétrique (500 points au plus) |
| `PATCH` | `/api/randonnees/{id}` | Renommer : `{"nom": "..."}` |
| `DELETE` | `/api/randonnees/{id}` | Supprimer (`204`) |
| `GET` | `/api/randonnees/geojson` | FeatureCollection de toutes les traces simplifiées |
| `GET` | `/api/sante` | Vérifie que l'API et la base répondent |

### Base de données

Une seule table, `randonnee` :

| Colonne | Type | Rôle |
|---|---|---|
| `trace` | `geometry(LineStringZ, 4326)` | Tracé (longitude, latitude, altitude), index spatial GiST |
| `distance_m`, `denivele_positif_m`, `denivele_negatif_m`, `duree_s`, `altitude_max_m`, `altitude_min_m`, `nb_points`, `date_debut` | numériques / date | Statistiques calculées à l'import |
| `nom`, `nom_fichier` | texte | Nom affiché (modifiable) et fichier d'origine |
| `empreinte_sha256` | `CHAR(64) UNIQUE` | Empêche d'importer deux fois le même fichier |
| `gpx_original` | `TEXT` | Fichier complet, conservé pour recalculer si l'algorithme évolue |

## Choix techniques

### Calculs côté serveur, testés

Tous les calculs se trouvent dans [`backend/app/services/calculs.py`](backend/app/services/calculs.py).
Ce sont des fonctions pures, sans base ni FastAPI, couvertes par pytest sur des traces synthétiques
(montée régulière, plat bruité, aller-retour, absence d'altitude ou d'horodatage…).

- **Distance** : formule de haversine entre points consécutifs, en 2D, comme la plupart des
  applications de randonnée. Un test vérifie qu'elle correspond à `ST_Length(trace::geography)`
  de PostGIS à 0,5 % près.
- **Dénivelé** : l'altitude GPS est bruitée de quelques mètres. Additionner naïvement toutes les
  variations gonfle fortement le dénivelé. Sur un terrain plat avec ±3 m de bruit, le test
  `test_statistiques_plat_bruite` compte plusieurs centaines de mètres de D+ fictif. Le calcul se
  fait donc en deux étapes :
  1. **Lissage** par moyenne glissante sur une fenêtre de **50 m de distance** (et non d'un nombre
     de points), pour ne pas dépendre de la fréquence d'enregistrement du GPS. L'algorithme utilise
     deux indices glissants et une somme courante : il est en O(n).
  2. **Seuil d'hystérésis de 3 m** : une variation n'est comptée que lorsqu'elle dépasse 3 m
     depuis le dernier point de référence.
- **Durée** : écart entre le premier et le dernier point horodaté. Elle vaut `null` si le GPX
  n'est pas horodaté.
- **Parsing GPX** (gpxpy) : les segments sont concaténés et les itinéraires `<rte>` sont acceptés
  à défaut de traces. Les altitudes manquantes sont interpolées.

### PostGIS

- Le tracé est stocké en **`LINESTRING Z`**, ce qui place l'altitude dans la géométrie elle-même.
  Le profil altimétrique se reconstruit directement depuis la base.
- Pour la carte globale, PostGIS **simplifie les tracés** (`ST_SimplifyPreserveTopology`, ≈ 5 m)
  et les ramène en 2D (`ST_Force2D`). La réponse reste légère même avec beaucoup de randonnées.
- Les statistiques sont **précalculées à l'import** : la liste n'a pas besoin de lire les géométries.

### Front

- **Vue 3** (Composition API, `<script setup>`), **Vue Router** avec chargement à la demande des
  pages qui utilisent Leaflet et Chart.js.
- **Synchronisation profil → carte** : le profil renvoie latitude et longitude pour chaque point.
  Au survol, `ProfilAltimetrique` émet le point survolé, la vue le transmet en prop à `CarteTrace`,
  qui déplace un marqueur. Aucun appel réseau n'est nécessaire.
- Les objets Leaflet et Chart.js ne sont **pas rendus réactifs** : les proxys de Vue perturbent
  leur fonctionnement interne.
- **Proxy Vite** : en local, `/api` est redirigé vers le backend. En production, le front appelle
  l'API Render via `VITE_API_URL`, autorisée par CORS.

### Docker

- Une seule commande, `docker compose up`, lance la base, l'API et le front. Le backend attend que
  la base soit prête (healthcheck) puis applique les migrations Alembic au démarrage.
- L'image `imresamu/postgis` est utilisée à la place de `postgis/postgis` car elle est
  **multi-architecture** (amd64 et arm64, donc compatible Mac Apple Silicon). Elle est construite
  à partir des mêmes sources.
- La base est publiée sur le port **5433** de l'hôte, pour ne pas entrer en conflit avec un
  PostgreSQL déjà installé localement.
- Les tests d'API utilisent une base séparée `randos_test`, créée et migrée automatiquement :
  ils ne touchent jamais aux données de développement.

## Pistes d'amélioration

- Durée en mouvement (hors pauses) et vitesse moyenne, en passant en `LineStringZM` pour garder
  le temps de chaque point.
- Synchronisation inverse (survol de la carte → point sur le profil).
- Recherche, tri et filtres dans la liste ; statistiques cumulées par année.
- Export GPX, images de production (build Vite servi par Nginx).

## Crédits

- Fonds de carte et données cartographiques : © [contributeurs OpenStreetMap](https://www.openstreetmap.org/copyright).
- Bibliothèques : Vue.js, Vite, Leaflet, Chart.js, FastAPI, SQLAlchemy, GeoAlchemy2, Alembic, gpxpy, PostGIS.
