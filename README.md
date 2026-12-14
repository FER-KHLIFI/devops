# AccessNode — contrôle d'accès RFID avec journalisation, supervision et chaîne DevOps

Projet ESPRIM EET3S1.3-TVD 2026–2027 — Firas Khlifi et Mhennia Belhadj Ammar.

```
Nœud C++ (HAL simulée) --MQTT JSON v1--> Mosquitto --> API FastAPI --> SQLite
                                                          |--> /metrics --> Prometheus --> Grafana
```

## Prérequis

- Docker Desktop démarré et Git. Rien d'autre n'est nécessaire.
- Les commandes sont à lancer en PowerShell depuis la racine du dépôt.

```powershell
git clone https://github.com/FER-KHLIFI/devops.git
```

```powershell
cd devops
```

## 1. Lancer l'application

Créer le fichier `.env` (ignoré par Git), puis y remplacer le jeton administrateur :

```powershell
Copy-Item .env.example .env
```

```powershell
docker compose up --build -d
```

| Service | Adresse |
|---|---|
| Tableau de bord AccessNode | http://127.0.0.1:8001/dashboard |
| Prometheus | http://127.0.0.1:9090 |
| Grafana | http://127.0.0.1:3002 |

Le journal demande le jeton administrateur. Les identifiants de badge y sont pseudonymisés (`B-…`).
L'`event_id` est normalisé (UUID en minuscules) avant l'insertion : le même identifiant écrit en majuscules
ne crée pas de doublon.

## 2. Lancer le simulateur du nœud

```powershell
docker build -t accessnode-node -f node/Dockerfile .
```

```powershell
docker run --rm -it --network accessnode_default accessnode-node
```

| Commande | Effet |
|---|---|
| `badge RFID-001` | badge actif (accès accordé) ; `RFID-003` révoqué ; tout autre : inconnu |
| `time 1500` | avance l'horloge simulée (ms) |
| `door open` / `door closed` | contact de porte ; ouverte plus de 10 s : alarme |
| `door error` | défaut injecté : capteur en panne |
| `network off` / `network on` | défaut injecté : perte de communication |
| `status`, `quit` | état, sortie |

## 3. Tests

Nœud C++ (build, tests unitaires et simulateur, couverture de tout `src/`, seuil 80 %) :

```powershell
docker build -t accessnode-cpp-ci:1 -f ops/ci/cpp.Dockerfile ops/ci
```

```powershell
docker run --rm -v "${PWD}:/src" -w /src accessnode-cpp-ci:1 sh ops/ci/test-cpp.sh
```

Passerelle Python :

```powershell
docker run --rm -v "${PWD}:/src" -w /src/backend python:3.12-slim sh -c "pip install -q -r requirements-dev.txt && pytest -q tests --cov=. --cov-config=../.coveragerc --cov-fail-under=80"
```

Les tests d'intégration et système (`tests/system`) s'exécutent contre l'environnement de staging déployé
par le pipeline.

## 4. Chaîne DevOps

```powershell
docker compose -f docker-compose.devops.yml up -d --build
```

Jenkins (8080), SonarQube (9001), Nexus (8081). Le job `accessnodes` exécute le `Jenkinsfile`.
Voir [docs/CI-CD.md](docs/CI-CD.md).

## Documents

| Sujet | Fichier |
|---|---|
| Architecture et formats de message | `docs/ARCHITECTURE.md` |
| Sécurité | `docs/SECURITE.md` |
| Exigences, traçabilité, incidents | `docs/validation/` |
| Stratégie Git | `docs/GESTION_CONFIGURATION.md` |
| Revues formelles | `docs/revues/` |
| Audit de conformité | `docs/AUDIT_CONFORMITE.md` |

Prototype pédagogique : ne pas l'utiliser pour commander une porte réelle.
