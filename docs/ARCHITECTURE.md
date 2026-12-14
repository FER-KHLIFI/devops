# Architecture technique — AccessNode

## 1. Vue d'ensemble

```mermaid
flowchart LR
    subgraph Noeud["Nœud embarqué (C++17)"]
        RFID[Lecteur RFID<br/>capteur 1] --> HAL
        PORTE[Contact de porte<br/>capteur 2] --> HAL
        HAL[HAL<br/>include/hal.hpp] --> CTRL[AccessController]
        CTRL --> NODE[AccessNode<br/>logique de décision]
        CTRL --> GACHE[Gâche électrique<br/>actionneur 1]
        CTRL --> ALARME[Alarme porte<br/>actionneur 2]
        CTRL --> PUB[MqttPublisher<br/>event_json]
    end
    PUB -- "accessnode/events QoS 1<br/>accessnode/status (Last Will)" --> MQTT[(Mosquitto)]
    MQTT --> API[Passerelle FastAPI<br/>main.py]
    API --> STORE[store.py<br/>validation + dédup]
    STORE --> DB[(SQLite)]
    API -- "/events /stats (jeton)" --> DASH[Dashboard web]
    API -- "/metrics" --> PROM[Prometheus]
    PROM --> GRAF[Grafana<br/>7 panneaux, 3 alertes]
    GRAF -- webhook --> RECV[Récepteur d'alertes]
```

La logique (`AccessNode`, `AccessController`, `event_json`) ne dépend d'aucun matériel ni de
libmosquitto : elle est compilée dans `accessnode_core` et testée sur PC. Une cible réelle (ESP32,
Raspberry Pi) fournit ses propres implémentations des interfaces de `hal.hpp`.

## 2. Matériel simulé

| Élément | Interface HAL | Simulation (`src/main.cpp`) | Test (fake) |
|---|---|---|---|
| Lecteur RFID | `IBadgeReader::poll()` | commande `badge <ID>` | `FakeReader` |
| Contact de porte | `IDoorSensor::read()` → `Open/Closed/Error` | `door open|closed|error` | `FakeDoor` |
| Gâche | `ILockActuator::setUnlocked()` (position sûre : verrouillée) | affichage `lock=` | `FakeLock` |
| Alarme | `IAlarmActuator::setActive()` | affichage `alert=` | `FakeAlarm` |
| Liaison réseau | `ILinkMonitor::isUp()` | `network on|off` | `FakeLink` |
| Horloge | paramètre `nowMs` | `time <ms>` | valeurs fixes |

## 3. Séquence d'un passage de badge

```mermaid
sequenceDiagram
    participant U as Utilisateur
    participant C as AccessController
    participant N as AccessNode
    participant G as Gâche
    participant M as Mosquitto
    participant A as Passerelle
    participant D as SQLite
    U->>C: présente RFID-001 (poll)
    C->>N: presentBadge(id, t)
    N-->>C: ACCESS_GRANTED (déverrouillage jusqu'à t+3 s)
    C->>G: setUnlocked(true)
    C->>M: PUBLISH accessnode/events (QoS 1)
    M-->>C: PUBACK
    M->>A: message
    A->>A: validate_event (schéma, UUID, UTC…)
    A->>D: INSERT OR IGNORE (event_id unique)
    A->>A: métriques stored / decision
    Note over C,G: à t+3 s : update() → setUnlocked(false)
```

## 4. Format d'événement (REQ-I01)

```json
{"version":1,"event_id":"550e8400-e29b-41d4-a716-446655440001","badge_id":"RFID-001",
 "timestamp":"2026-11-27T12:30:00Z","door_state":"closed","decision":"ACCESS_GRANTED"}
```

Décisions : `ACCESS_GRANTED`, `BADGE_REVOKED`, `BADGE_UNKNOWN`, `BADGE_INVALID` (badge publié `INVALID`),
`NETWORK_UNAVAILABLE`. Les lectures en double (< 1 s) ne produisent pas d'événement.
Topic d'état : `accessnode/status` = `online` (retenu) / `offline` (Last Will).

## 5. Modèle de données

```sql
CREATE TABLE access_events (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  event_id TEXT UNIQUE NOT NULL,   -- UUID canonique (minuscules) → déduplication
  badge_id TEXT NOT NULL,          -- pseudonyme B-… (HMAC-SHA-256), jamais l'identifiant réel
  decision TEXT NOT NULL,
  timestamp TEXT NOT NULL,         -- ISO 8601 UTC
  door_state TEXT NOT NULL);
CREATE INDEX idx_events_time ON access_events(timestamp);
```

## 6. API

| Route | Auth | Réponse |
|---|---|---|
| `GET /` | non | informations |
| `GET /health` | non | `{"status":"ok"}` (HEALTHCHECK Docker) |
| `GET /events?limit=1..1000&decision=` | `X-Admin-Token` ou `Authorization: Bearer` | événements, du plus récent au plus ancien ; 401 / 422 / 503 (jeton non configuré) |
| `GET /stats` | idem | `{total, allowed, denied}` |
| `GET /dashboard` | page publique, données protégées | tableau de bord (saisie du jeton) |
| `GET /metrics` | réseau interne | format Prometheus |

Métriques : `accessnode_mqtt_messages_total{result=stored|duplicate|rejected|error}`,
`accessnode_access_decisions_total{decision}`, `accessnode_ingest_latency_seconds` (histogramme),
`accessnode_last_event_timestamp_seconds`, `accessnode_mqtt_connected`.

## 7. Architecture Docker

| Projet compose / conteneurs | Rôle | Ports hôte (127.0.0.1) |
|---|---|---|
| `devops` : devops-jenkins, devops-sonarqube, devops-nexus | chaîne CI/CD, réseau `devops_default` | 8080, 9001, 8081 |
| `accessnode_phase4_accelere` (ancienne copie) : mqtt, api, prometheus, grafana | démonstration locale historique | 1884, 8001, 9090, 3002 |
| staging (créé par le pipeline) : accessnode-staging-mqtt, accessnode-staging-api | environnement de recette isolé | 8002 |
| supervision du staging : accessnode-staging-prometheus, accessnode-staging-grafana, accessnode-alert-receiver | métriques et alertes du staging | 9091, 3003 |

## 8. Pipeline Jenkins

```mermaid
flowchart LR
    A[Checkout] --> B[Build C++] --> C[Tests C++ + couverture] --> D[Tests Python + couverture]
    D --> E[Analyse statique<br/>ruff, bandit, pip-audit, cppcheck] --> F[Gitleaks]
    F --> G[Build images] --> H[Trivy<br/>CRITICAL corrigeable = échec]
    H --> I[SonarQube] --> J[Quality Gate<br/>API, bloquante]
    J --> K[Package versionné<br/>+ SHA256SUMS] --> L[Déploiement staging]
    L --> M[Tests système, défauts, perf] --> N[Publication Nexus<br/>+ téléchargement + sha256 -c]
```

Déclenchement : `pollSCM('H/2 * * * *')`. Paramètres : `ENABLE_SONAR` (défaut vrai), `ENABLE_NEXUS`,
`ENABLE_STAGING` (défaut vrai), `FAIL_ON_TRIVY`. Version : `0.5.0-b<numéro de build>`.
Dépôt Nexus : `accessnode-raw/accessnode/<version>/` (binaire du nœud, passerelle, sources, manifeste,
`SHA256SUMS`).
