# AccessNode — phase 4 accélérée

## Ce que contient cette version

- Simulateur C++ et publication MQTT de la phase 2 inchangés.
- Backend FastAPI avec abonnement MQTT intégré (plus besoin de `mqtt_listener.py`).
- SQLite avec `event_id` unique, validation du schéma MQTT v1, statistiques et dashboard avec filtres/recherche.
- Tests pytest et CTest.
- Export des métriques Prometheus, fichiers Docker Compose et source de données Grafana.

## Avant tout : sauvegarde

Ne remplace pas ton dossier précédent. Décompresse ce ZIP dans un dossier **nouveau**. La base `accessnode.db` précédente reste dans l'ancien dossier : elle n'est pas automatiquement copiée. Ne copie pas la base précédente dans ce projet : son ancien schéma n'est pas compatible avec la nouvelle version. La nouvelle base est créée automatiquement.

## Mode Ubuntu WSL sans Docker — conseillé d'abord

Ouvre ce dossier dans VS Code, puis dans le terminal Ubuntu :

```bash
sudo apt install -y build-essential cmake libmosquitto-dev python3-venv mosquitto
cmake -S . -B build -DACCESSNODE_WITH_MQTT=ON
cmake --build build
ctest --test-dir build --output-on-failure
cd backend
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pytest -q
python -m uvicorn main:app --reload
```

Le broker Mosquitto existant doit être actif sur `127.0.0.1:1883`. Si non, démarrer dans un autre terminal : `sudo service mosquitto start`. Ne lance pas un deuxième broker sur le même port.

Ouvre `http://127.0.0.1:8000/dashboard` pour voir le dashboard. Dans un deuxième terminal Ubuntu, depuis la racine de ce nouveau projet, lance `./build/accessnode`, puis `badge RFID-003`. Le nouveau backend reçoit et journalise cet événement automatiquement. **Ne lance plus `mqtt_listener.py` : l'API écoute MQTT elle-même.** Si l'ancien serveur Uvicorn utilise déjà 8000, arrête-le avec Ctrl+C avant de lancer la nouvelle version.

## Mode Docker Compose — optionnel, après validation du mode local

Depuis la racine : `docker compose up --build -d`. Visite `http://127.0.0.1:8001/dashboard`, `http://127.0.0.1:9090` et `http://127.0.0.1:3002`.

**Attention :** le Compose utilise un broker sur le port hôte **1884**, et une base de données **différente** du mode local. Le simulateur C++ présent se connecte par défaut au port 1883 : ses messages ne seront donc pas transmis au conteneur MQTT sur 1884 sans adaptation. Utilise le mode local en premier pour le test complet. Ne jamais exposer les ports au réseau public, ce stack est une maquette non sécurisée.

## CI/CD (Jenkins, SonarQube, Nexus, Gitleaks, Trivy)

Voir [docs/CI-CD.md](docs/CI-CD.md). Stack locale :

```bash
docker compose -f docker-compose.devops.yml up -d --build
```

## Ce qui reste à réaliser pour satisfaire l'ensemble du cahier des charges

- Authentification complète et rôles admin, pseudonymisation des badges et séparation des droits.
- Révocation persistante et synchronisation des badges avec le contrôleur.
- Vérification des limites de temporisation et injection de défauts (19 exigences).
- Tests performance p95 (1000 décisions), 24h de déduplication, reprise <30s et sécurité.
- 4 panneaux Grafana + 2 alertes (pipeline Jenkins / Sonar / Nexus / scans : voir docs/CI-CD.md).
- Validation du binôme/encadrant et documentation finale.

Les secrets MQTT et API ne sont **pas configurés** dans cette démonstration. Utiliser uniquement sur machine locale et badges fictifs.
