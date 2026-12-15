---
title: "AccessNode — Contrôle d'accès par badge RFID avec journalisation, supervision et intégration DevOps"
---

<div class="cover" markdown="1">

# AccessNode

## Contrôle d'accès par badge RFID avec journalisation, supervision et intégration DevOps

**Rapport de projet**

Module : Test, validation et DevOps pour les systèmes cyberphysiques (EET3S1.3-TVD)

ESPRIM — Année universitaire 2026–2027

Réalisé par : **Mhennia Belhadj Ammar** et **Firas Khlifi**

Encadrante : Samia Ben Ismail

Dépôt : https://github.com/FER-KHLIFI/devops — version 0.5.0 — décembre 2026

</div>

<div class="toc-page" markdown="1">

## Sommaire

1. Présentation du système
2. Exigences et analyse des risques
3. Stratégie et plan de test
4. Conception des tests
5. Intégration et livraison continues
6. Résultats et preuves
7. Matrice de traçabilité
8. Défauts injectés et incidents
9. Bilan critique et répartition du travail
10. Annexes et références

</div>

# 1. Présentation du système

## 1.1 Contexte et objectif

Les systèmes cyberphysiques associent un traitement logiciel à des capteurs et des actionneurs qui
agissent sur le monde réel. Une erreur logicielle n'y produit pas seulement un résultat faux : elle peut
ouvrir une porte qui devait rester fermée. Ces systèmes exigent donc une démarche de test et de
validation rigoureuse, et une chaîne de livraison qui empêche une régression d'atteindre la production.

AccessNode est un système de contrôle d'accès par badge RFID. Un nœud embarqué lit un badge, décide
d'ouvrir ou non une gâche électrique et publie chaque tentative ; une passerelle valide, journalise et
expose ces événements, tandis qu'une supervision détecte les pannes. Conformément au cahier des charges
du module, l'objectif n'est pas la complexité fonctionnelle mais la qualité de la démarche :
exigences vérifiables, tests automatisés à plusieurs niveaux, intégration continue, analyses de qualité
et de sécurité, publication d'artefacts, supervision et preuves.

Une petite structure (local technique, atelier, salle de matériel) souhaite réserver l'accès d'un local
aux personnes autorisées et conserver une trace de chaque tentative. Le responsable doit consulter
l'historique et être alerté si le dispositif cesse de fonctionner.

Trois difficultés structurent le projet :

- **Sûreté et sécurité** : la gâche ne doit jamais s'ouvrir pour un badge non autorisé, ni rester
  ouverte, ni s'ouvrir en cas de panne (comportement *fail-secure*). Le journal contient des données
  personnelles et doit être protégé.
- **Testabilité sans matériel** : l'équipe ne dispose pas d'un banc matériel ; la logique doit être
  séparée du matériel par une couche d'abstraction (HAL) et entièrement testable sur PC.
- **Livraison fiable** : chaque modification doit être construite, testée, analysée et publiée
  automatiquement, avec des portes qualité bloquantes.

La problématique est donc : *comment concevoir un contrôle d'accès simple mais sûr, et démontrer par
une chaîne CI/CD outillée et des preuves reproductibles qu'il satisfait ses exigences ?*

## 1.2 Architecture

<div class="figure" markdown="1">

```text
 Lecteur RFID ─┐                                      ┌─> Dashboard (jeton)
 Contact porte ─┤  HAL ─> AccessController ─> MQTT ─> Mosquitto ─> Passerelle FastAPI ─> SQLite
 Gâche   <──────┤           │ AccessNode      (QoS 1)               │ /metrics
 Alarme  <──────┘           │ (décision)                             v
                            └─ event_json                    Prometheus ─> Grafana ─> webhook
```

</div>

Le **nœud** (C++17) comprend trois éléments compilés dans la bibliothèque `accessnode_core`, sans
dépendance matérielle : `AccessNode` (décision), `AccessController` (boucle de contrôle qui ne
communique qu'avec la HAL) et `event_json` (sérialisation). Le **publieur MQTT** (libmosquitto) est
un adaptateur réseau optionnel. La **passerelle** (Python, FastAPI) consomme les événements, les
valide, les stocke dans SQLite et expose API, tableau de bord et métriques.

## 1.3 Matériel simulé et HAL

| Élément | Rôle | Interface HAL | Position sûre |
|---|---|---|---|
| Lecteur RFID | capteur 1 | `IBadgeReader::poll()` | — |
| Contact de porte | capteur 2 | `IDoorSensor::read()` → Open / Closed / Error | — |
| Gâche électrique | actionneur 1 | `ILockActuator::setUnlocked()` | verrouillée |
| Alarme | actionneur 2 | `IAlarmActuator::setActive()` | inactive |
| Liaison réseau | surveillance | `ILinkMonitor::isUp()` | — |

Au démarrage, le contrôleur force la gâche en position verrouillée. Une erreur de lecture de la porte
conserve le dernier état connu et ne peut jamais provoquer d'ouverture. Une cible réelle (ESP32,
Raspberry Pi) n'aurait qu'à implémenter ces cinq interfaces.

## 1.4 Logique de décision

La décision suit la table de décision du §4.2 : format invalide → `BADGE_INVALID` ; lecture identique
à moins d'une seconde → ignorée ; badge inconnu → `BADGE_UNKNOWN` ; révoqué → `BADGE_REVOKED` ;
réseau indisponible → `NETWORK_UNAVAILABLE` ; sinon `ACCESS_GRANTED` et déverrouillage pendant 3 s.
La gâche se reverrouille à 3 s ou immédiatement en cas de perte de liaison ; l'alarme se déclenche si
la porte reste ouverte plus de 10 s.

## 1.5 Séquence d'un passage

1. Le contrôleur lit la porte et la liaison, met à jour l'état (`update`), puis interroge le lecteur.
2. `presentBadge` rend la décision ; le contrôleur commande la gâche et l'alarme.
3. L'événement est sérialisé (UUID v4, horodatage UTC) et publié en QoS 1 sur `accessnode/events` ;
   le publieur attend l'accusé de réception (PUBACK) du broker.
4. La passerelle valide le message, l'insère avec `INSERT OR IGNORE` (clé unique `event_id`), met à jour
   ses métriques ; un message invalide est compté comme rejeté sans interrompre le service.

## 1.6 Interfaces, modèle de données et API

Table `access_events(id, event_id UNIQUE, badge_id, decision, timestamp, door_state)` avec un index sur
`timestamp`. L'`event_id` est normalisé en UUID canonique pour que la déduplication ne dépende pas de
la casse (correctif INC-04).

| Route | Authentification | Rôle |
|---|---|---|
| `GET /health` | aucune | disponibilité (utilisée par le HEALTHCHECK Docker) |
| `GET /events?limit=&decision=` | `X-Admin-Token` ou `Bearer` | journal filtrable (1 à 1000 événements) |
| `GET /stats` | idem | totaux accordés / refusés |
| `GET /dashboard` | page publique, données protégées | consultation web |
| `GET /metrics` | réseau interne | métriques Prometheus |

Si le jeton administrateur n'est pas configuré côté serveur, les routes protégées répondent 503 :
l'API est fermée par défaut (*fail closed*) au lieu d'être ouverte.


## 1.7 Format de message (JSON version 1, sujet `accessnode/events`, QoS 1)

```json
{"version":1,"event_id":"550e8400-e29b-41d4-a716-446655440001","badge_id":"RFID-001",
 "decision":"ACCESS_GRANTED","timestamp":"2026-12-14T10:00:00Z","door_state":"closed"}
```

Tout champ manquant, type incorrect, valeur hors énumération ou horodatage non UTC entraîne le rejet.
Le badge est pseudonymisé (`B-…`, HMAC-SHA-256) avant d'être enregistré.

# 2. Exigences et analyse des risques

## 2.1 Origine du référentiel

Un premier cahier (v1.0, 27/10, 18 exigences) a été reformulé dans un journal de revue (29/10, 10 anomalies
potentielles) en 19 exigences vérifiables. **La revue formelle n'a pas encore été tenue ni signée par le
binôme** (voir `docs/revues/REVUE_EXIGENCES.md`).

## 2.2 Exigences

| ID | Prio | Énoncé | Critère d'acceptation | Risque |
|---|---|---|---|---|
| REQ-F01 | P1 | Un seul événement par présentation de badge | Lectures identiques à moins de 1 s ignorées | R-06 (4) |
| REQ-F02 | P1 | Accès accordé seulement à un badge listé et actif | Badge actif accordé, révoqué refusé | R-04 (6) |
| REQ-F03 | P1 | Refus des badges inconnus, révoqués ou malformés | Chaque partition refusée avec son motif | R-01 (6) |
| REQ-F04 | P1 | Déverrouillage 3,0 ± 0,2 s après la décision | Gâche reverrouillée à 3,0 s | R-02 (6) |
| REQ-F05 | P1 | État de la porte lu au moins toutes les 200 ms | Au plus 200 ms entre deux lectures (horloge simulée) | R-05 (6) |
| REQ-F06 | P1 | Alerte si porte ouverte strictement plus de 10 s | Pas d'alerte à 10,0 s, alerte à 10,1 s, annulée à la fermeture | R-05 (6) |
| REQ-F07 | P2 | Journal horodaté avec identifiant de badge pseudonymisé | UUID, UTC ISO 8601, décision ; aucun identifiant en clair | R-06 (4) |
| REQ-F08 | P2 | Consultation du journal par un administrateur authentifié | Limites 1..1000, filtre, ordre récent d'abord | R-07 (6) |
| REQ-F09 | P2 | Publication des métriques d'accès, refus, erreurs et état | Séries présentes dès le démarrage | R-10 (2) |
| REQ-F10 | P1 | Rejet des messages non conformes | Aucune écriture, compteur de rejets incrémenté | R-03 (9) |
| REQ-N01 | P1 | Décision en moins de 500 ms au 95e percentile | p95 < 500 ms sur 1000 requêtes | R-08 (4) |
| REQ-N02 | P2 | Reprise après redémarrage de la passerelle en moins de 30 s | /health répond en moins de 30 s | R-09 (4) |
| REQ-N03 | P2 | Déduplication par event_id | 100 événements rejoués = 1 entrée chacun | R-06 (4) |
| REQ-N04 | P2 | Au moins 4 panneaux et 2 alertes | Vérifié dans les fichiers provisionnés | R-10 (2) |
| REQ-S01 | P1 | Perte de communication : verrouillage maintenu | Aucun accès réseau coupé ; reprise au retour | R-02 (6) |
| REQ-S02 | P1 | Journal réservé aux administrateurs authentifiés | 401 sans jeton valide, 503 sans jeton serveur | R-07 (6) |
| REQ-S03 | P1 | Aucun secret dans Git ni dans les journaux | Gitleaks : 0 fuite (étape bloquante) | R-07 (6) |
| REQ-I01 | P1 | Message JSON v1 complet, sinon rejet | Champs version (= 1), event_id, badge_id, timestamp, decision, door_state | R-03 (9) |
| REQ-C01 | P1 | Passerelle en image Docker ; logique séparée du matériel par une HAL | Image construite et saine ; contrôleur testé avec HAL simulée | R-09 (4) |

## 2.3 Analyse des risques

Score = probabilité × impact (1 à 3). Matrice de criticité :

| Probabilité \ Impact | 1 | 2 | 3 |
|---|---|---|---|
| 3 | — | R-P01 | R-03 |
| 2 | — | R-06, R-08, R-09 | R-01, R-02, R-04, R-05, R-07 |
| 1 | — | R-10 | — |

| ID | Risque (événement → conséquence) | P | I | Score | Exigences | Tests qui l'atténuent |
|---|---|---|---|---|---|---|
| R-03 | Message MQTT malformé accepté → commande indue | 3 | 3 | **9** | F10, I01 | `test_up_malformed_frames_rejected`, IT-03, UN-10 à UN-12 |
| R-01 | Badge inconnu accepté → intrusion | 2 | 3 | 6 | F02, F03 | UN-02, UN-04, IT-04 |
| R-02 | Panne réseau → serrure ouverte | 2 | 3 | 6 | S01, F04 | UN-05, UN-08, UN-13, FI-02 |
| R-04 | Badge révoqué resté actif | 2 | 3 | 6 | F02, F03 | UN-03, UN-15, IT-04 |
| R-05 | Capteur de porte bloqué → alerte absente | 2 | 3 | 6 | F05, F06 | UN-07, UN-14, UN-17 |
| R-07 | API exposée ou secret divulgué | 2 | 3 | 6 | S02, S03, F08 | `test_up_auth_matrix`, ST-02, Gitleaks |
| R-06 | Journal perdu ou dupliqué | 2 | 2 | 4 | F07, N03 | IT-02, UN-09 |
| R-08 | Latence élevée → accès retardé | 2 | 2 | 4 | N01 | UN-16, PF-01, PF-03 |
| R-09 | Redémarrage lent → indisponibilité | 2 | 2 | 4 | N02, C01 | FI-03, ST-01 |
| R-10 | Métriques ou alertes absentes → incident non détecté | 1 | 2 | 2 | F09, N04 | `test_up_metric_series_exist_at_zero`, campagne d'alertes |

## 2.4 Risques projet


| ID | Risque | P | I | Score | Atténuation |
|---|---|---|---|---|---|
| R-P01 | Pas de lecteur RFID ni de serrure réels | 3 | 2 | 6 | HAL et simulateur (SIL) ; aucun résultat HIL revendiqué |
| R-P02 | Jenkins, SonarQube, Nexus trop complexes → pipeline incomplet | 2 | 3 | 6 | Pipeline construit par étapes, chaque étape vérifiée par un build |
| R-P03 | Coordination du binôme → revues en retard | 2 | 2 | 4 | Pull Requests, listes de contrôle, répartition explicite |

# 3. Stratégie et plan de test

Plan complet : `docs/validation/PLAN_DE_TEST.md` (structure ISO/IEC/IEEE 29119-3). La profondeur des tests
suit le score de risque ; le risque R-03 (score 9) reçoit en plus du fuzzing.

## 3.1 Objet et périmètre
Objet : nœud C++ à HAL simulée, communication MQTT JSON v1, passerelle FastAPI, journal SQLite, supervision.

Testé : autorisation et refus des badges, gâche, porte et alarme, perte de communication, validation des
messages, journal, contrôle d'accès, métriques, performance, reprise, chaîne CI/CD.

Non testé : matériel réel (HIL), résistance physique, clonage RFID, disponibilité 24/7.

## 3.2 Niveaux, types et environnements
| Niveau | Contenu | Outil | Environnement | Déclenchement |
|---|---|---|---|---|
| Unitaire embarqué | UN-01 à UN-17, SIM-01 à SIM-03 | CTest, gcovr | conteneur `accessnode-cpp-ci` | chaque build |
| Unitaire applicatif | `backend/tests` | pytest, pytest-cov | Jenkins | chaque build |
| Intégration | IT-01 à IT-04 (nœud → broker → API → base) | pytest | staging Docker | après déploiement |
| Système / smoke | ST-01, ST-02 | pytest, httpx | staging Docker | après déploiement |
| Robustesse | FI-02 (broker coupé), FI-03 (API redémarrée) | pytest, docker | staging Docker | après déploiement |
| Performance | PF-01 à PF-03, UN-16 | pytest | staging Docker | après déploiement |
| Statique et sécurité | cppcheck, ruff, bandit, pip-audit, SonarQube, Gitleaks, Trivy | — | Jenkins | chaque build |
| Acceptation | scénario de démonstration | manuel | staging | avant v1.0 |

## 3.3 Doublures et données
HAL simulée (lecteur, porte, gâche, alarme, liaison), horloge simulée, faux client MQTT, base temporaire.
Badges fictifs `RFID-001` à `RFID-003`. Aucune donnée personnelle réelle.

## 3.4 Critères
- **Entrée** : compilation réussie, environnement de staging sain.
- **Sortie** : 100 % des tests réussis ; couverture de lignes ≥ 80 % par composant ; 0 bug et 0
  vulnérabilité nouveaux, hotspots revus ; 0 secret ; 0 vulnérabilité critique corrigeable ; toute exigence
  CONFORME dans la matrice générée.
- **Acceptation** : critères de chaque exigence (`exigences.json`) satisfaits.
- **Suspension** : environnement de staging indisponible ou échec d'une étape bloquante.

## 3.5 Revues formelles et analyse statique

| Revue | État | Document |
|---|---|---|
| Revue des exigences (liste de contrôle, anomalies, décisions) | tenue, compte rendu déposé par Mhennia le 16/12 (`dc84ebe`) : 10 anomalies acceptées, 4 nouvelles, accord sous réserve de NA-01 et NA-02, corrigées | `docs/revues/REVUE_EXIGENCES.md` |
| Revue du code par Pull Request | tenue le 14/12, PR n° 6 approuvée, 1 remarque et 1 question traitées | `docs/revues/REVUE_CODE.md` |

L'analyse statique (cppcheck, ruff, bandit, SonarQube) tourne à chaque build et ses écarts sont corrigés
avant livraison.

# 4. Conception des tests

## 4.1 Techniques appliquées

| Technique | Application |
|---|---|
| Partitions d'équivalence | badges actif / révoqué / inconnu / malformé ; trames valides / invalides (11 classes) ; jeton absent / faux / mal formé / valide |
| Valeurs limites | déverrouillage 2,8 / 2,999 / 3,0 / 3,2 s ; anti-rebond 999 / 1000 ms ; alarme 9,9 / 10,0 / 10,1 s ; longueur de badge 0 / 64 / 65 ; `limit` 0 / 1 / 1000 / 1001 |
| Table de décision | décision de `presentBadge` (6 règles, §4.2) |
| Transitions d'états | gâche verrouillée ↔ déverrouillée ; porte fermée ↔ ouverte ↔ alarme ; liaison active ↔ perdue |
| Estimation d'erreur / fuzzing | JSON tronqué, 10 000 accolades, UTF-8 invalide, injection SQL dans `badge_id` |

## 4.2 Table de décision

| Règle | Format valide | Doublon < 1 s | Connu | Actif | Réseau | Décision | Gâche |
|---|---|---|---|---|---|---|---|
| R1 | non | — | — | — | — | BADGE_INVALID | verrouillée |
| R2 | oui | oui | — | — | — | ignorée (pas d'événement) | inchangée |
| R3 | oui | non | non | — | — | BADGE_UNKNOWN | verrouillée |
| R4 | oui | non | oui | non | — | BADGE_REVOKED | verrouillée |
| R5 | oui | non | oui | oui | non | NETWORK_UNAVAILABLE | verrouillée |
| R6 | oui | non | oui | oui | oui | ACCESS_GRANTED | déverrouillée 3 s |

## 4.3 Exemples commentés

**Valeurs limites (UN-05).** La gâche doit rester ouverte 3 s. On teste juste avant la borne (2,999 s :
ouverte), sur la borne (3,0 s : verrouillée) et après. Une erreur de comparaison (`>` au lieu de `>=`) est
ainsi détectée.

**Partitions d'équivalence (`test_up_malformed_frames_rejected`).** Onze trames invalides, une par classe
(JSON tronqué, mauvaise version, type faux…). Une seule valeur par classe suffit à représenter la classe.

**Transitions d'états (UN-07, UN-13).** Porte fermée → ouverte → alarme (après plus de 10 s) → fermée,
alarme annulée.

**Estimation d'erreur.** 10 000 accolades ouvrantes, UTF-8 invalide et injection SQL dans `badge_id` : le
service compte un rejet et continue.

# 5. Intégration et livraison continues

## 5.1 Architecture et gestion de configuration

```text
GitHub --pollSCM (2 min)--> Jenkins --> SonarQube (qualité) | Nexus (artefacts)
                                |--> staging Docker (broker + API) --> Prometheus --> Grafana
```

Branches `feature/*`, `fix/*`, `docs/*` fusionnées dans `main` par Pull Request ; branches `defaut/*` jamais
fusionnées (`docs/GESTION_CONFIGURATION.md`). Les Pull Requests n° 1 à 5 ont été fusionnées sans relecture
(écart reconnu) ; la n° 6 a été relue et approuvée avant fusion.

## 5.2 Étapes et portes

| Étape | Contenu | Bloquant |
|---|---|---|
| Checkout, Prepare | code, version `0.5.0-b<build>`, outils | oui |
| Tests et analyses (**en parallèle**) | C++ : build, tests, couverture de tout `src/` · Python : tests, couverture · ruff, bandit, pip-audit, cppcheck · Gitleaks | oui (pip-audit : avertissement) |
| Build Images, Trivy | images Docker, vulnérabilités, SBOM CycloneDX | CRITICAL corrigeable |
| SonarQube, Quality Gate | analyse et attente du verdict | oui |
| Package | binaire, passerelle, sources, images, SBOM, empreintes | oui |
| Deploy Staging, System Tests | intégration, système, robustesse, performance | oui |
| Traçabilité | matrice `reports/traceability.md` | oui |
| Publish Nexus | branche `main` seulement, avec vérification des empreintes | oui |

Les déploiements utilisent `ops/staging/deploy.sh` (`docker run`) car le conteneur Jenkins n'a pas le
module Compose. DAST (ZAP) et promotion manuelle, recommandés par le cahier des charges, ne sont pas en place.

## 5.3 Justification des outils

| Besoin | Outil | Raison |
|---|---|---|
| Orchestration | Jenkins déclaratif | imposé par le module, pipeline versionné |
| Qualité | SonarQube + cppcheck | SonarQube Community n'analyse pas le C++, couvert par cppcheck et gcovr |
| Secrets / SAST / SCA | Gitleaks, bandit, pip-audit | rapides, bloquants ou rapportés |
| Images | Trivy | vulnérabilités et SBOM CycloneDX |
| Artefacts | Nexus (dépôt raw) | binaire, sources, images et SBOM versionnés, empreintes vérifiées |
| Supervision | Prometheus + Grafana | métriques applicatives et de Jenkins |

# 6. Résultats et preuves

## 6.1 Build de référence : #25 (`9a72c02`, 14/12/2026)

| Contrôle | Résultat |
|---|---|
| Tests C++ (unitaires et simulateur) | 20/20 ; couverture des lignes de tout `src/` : 98 % (201/205) |
| Tests Python | 31/31 ; couverture 100 % (181/181) |
| Intégration, système, robustesse, performance | 11/11 |
| Analyse statique | ruff, cppcheck, bandit : aucun défaut bloquant ; pip-audit : aucune vulnérabilité connue |
| Gitleaks | aucune fuite |
| SonarQube | Quality Gate OK (nouvelles violations 0, couverture du nouveau code 100 %, duplication 0 %) |
| Trivy | API : 47 HIGH, 0 CRITICAL ; nœud : 46 HIGH, 0 CRITICAL |
| Traçabilité | 19/19 exigences conformes |
| Nexus | non publié sur ce build (branche) ; voir le build #35 ci-dessous |

Le build **#35** (`21959e7`, `main`, après fusion de la PR n° 6) a réussi et publié la version `0.5.0-b35`
dans Nexus : 10 fichiers (binaire, passerelle, sources, images Docker, SBOM, manifeste, empreintes), envoyés
(HTTP 201), retéléchargés et vérifiés par `sha256sum`.

## 6.2 Performance (build #25, poste de développement)

| Mesure | Échantillon | p50 | p95 | p99 | Autres |
|---|---|---|---|---|---|
| Latence API | 1000 requêtes | 3,98 ms | 6,64 ms | 9,64 ms | 242,9 req/s, 0 erreur |
| Ingestion MQTT | 1000 événements | — | — | — | 1000/1000 stockés, 235,7 évén./s |
| Bout en bout | 200 événements | 7,20 ms | 13,38 ms | 14,07 ms | max 14,10 ms |
| Redémarrage de l'API | 1 | — | — | — | santé en 1,41 s, journal conservé |
| Coupure du broker | 1 | — | — | — | détection 0,30 s, reconnexion 0,61 s |

Ce sont des ordres de grandeur, très en deçà des seuils (p95 < 500 ms, reprise < 30 s).

## 6.3 Supervision et sécurité

Le tableau de bord « AccessNode - Supervision » comporte dix panneaux : état du backend, connexion
MQTT, messages enregistrés, décisions d'accès, rejets et erreurs, latence d'ingestion p95, temps depuis
le dernier événement. Trois règles d'alerte sont provisionnées, avec notification par webhook :

| Alerte | Condition | Test du 14/12/2026 |
|---|---|---|
| Backend indisponible | `up{job="accessnode"} < 1` pendant 1 min | API arrêtée : *firing* en 120 s, notification reçue, retour à la normale 55 s après redémarrage |
| Liaison MQTT perdue | `accessnode_mqtt_connected < 1` pendant 1 min | broker arrêté : *firing* en 115 s, notification reçue, retour à la normale en 55 s |
| Erreurs et rejets MQTT | `increase(rejected|error [5m]) > 0` | ne s'est pas déclenchée → défaut INC-08 corrigé ; retest (build #22) : *firing* 51 s après une trame invalide |


Trois panneaux supplémentaires supervisent Jenkins (résultat et durée du dernier build, disponibilité) à
partir du plugin « Prometheus metrics ».

- **Secrets** : Gitleaks bloquant ; credentials Jenkins ; jeton transmis par variable nommée ; traces
  shell désactivées (`set +x`) dans les étapes sensibles ; jeton de staging aléatoire hors dépôt.
- **API** : jeton obligatoire, comparaison en temps constant, validation stricte des messages.
- **Images** : l'image API passe de 54 HIGH (build #17) à 47 HIGH (paquets Debian), 0 CRITICAL au build #23, après retrait de `pip` ; les vulnérabilités
  restantes concernent des paquets Debian 13 sans correctif publié (`affected`, `fix_deferred`).
  Politique : CRITICAL corrigeable bloquant, HIGH corrigeable bloquant sur option, tout est rapporté.
- **Jenkins** : l'audit a relevé un accès anonyme complet. L'authentification a été activée le 14/12 avec une
  sauvegarde préalable de la configuration : accès réservé aux utilisateurs connectés, lecture anonyme et
  inscription désactivées (403 sans connexion). Restent les avis de sécurité de Jenkins 2.541.3 et de certains
  plugins (deux sans correctif publié) et la fin de support de Java 17.
  Le socket Docker monté dans Jenkins reste un risque accepté pour l'environnement pédagogique.

## 6.4 Captures d'écran

![SonarQube, projet AccessNode](../evidence/captures/05-sonar-gate.png){width=100%}

*SonarQube après le build #35 : Quality Gate réussi, 0 problème de sécurité et de fiabilité, aucun hotspot.*

![Grafana, supervision AccessNode et Jenkins](../evidence/captures/08-grafana.png){width=100%}

*Grafana (staging) : les sept panneaux applicatifs et les trois panneaux Jenkins.*

![Jenkins, build 35](../evidence/captures/01-jenkins-build-35.png){width=100%}

*Build #35 sur `main` : déclenché par un changement de code, réussi, tests sans erreur.*

![Nexus, version 0.5.0-b35](../evidence/captures/07-nexus.png){width=100%}

*Nexus, dépôt accessnode-raw : les fichiers de la version 0.5.0-b35 (la version b22 est conservée).*

![Grafana, règles d'alerte](../evidence/captures/10-grafana-alertes.png){width=100%}

*Les trois règles d'alerte provisionnées.*

![Pull Request 6 relue et approuvée](../evidence/captures/12-pr-revue.png){width=75%}

*Pull Request n° 6 : relecture, réponse et fusion.*

Autres captures attendues : `docs/soutenance/CAPTURES.md`.

# 7. Matrice de traçabilité

Générée par `tools/traceability.py` au build #25 ; le build échoue si une exigence n'est pas testée ou a un
test en échec.

| Exigence | Code | Tests exécutés | Verdict |
|---|---|---|---|
| REQ-F01 | access_node.cpp | UN-06, UN-09, test_it02 | conforme |
| REQ-F02 | access_node.cpp | UN-01, UN-03, UN-15, test_it04 | conforme |
| REQ-F03 | access_node.cpp | UN-02, UN-03, UN-04, test_it04 | conforme |
| REQ-F04 | access_node.cpp | UN-05, UN-13 | conforme |
| REQ-F05 | access_controller.cpp | UN-17, UN-14 | conforme |
| REQ-F06 | access_node.cpp | UN-07, UN-13 | conforme |
| REQ-F07 | store.py | test_up_badge_is_pseudonymized, test_insert_and_deduplicate, UN-10, UN-11, test_it01 | conforme |
| REQ-F08 | main.py | test_up_limit_boundaries, test_fetch_filter, test_st02 | conforme |
| REQ-F09 | main.py | test_up_metrics_counters, test_up_metric_series, test_st01 | conforme |
| REQ-F10 | store.py | test_up_malformed_frames, test_bad_json, test_it03 | conforme |
| REQ-N01 | ensemble | UN-16, test_pf01, test_pf03 | conforme |
| REQ-N02 | main.py | test_fi03, test_fi02, test_st01, test_up_database_unavailable, test_up_mqtt_lifecycle | conforme |
| REQ-N03 | store.py | test_insert_and_deduplicate, test_up_extra_fields, test_it02 | conforme |
| REQ-N04 | ops/grafana | test_up_supervision, test_up_metric_series | conforme |
| REQ-S01 | access_node.cpp | UN-08, UN-13, test_fi02 | conforme |
| REQ-S02 | main.py | test_protected_api, test_up_auth_matrix, test_up_fail_closed, test_st02 | conforme |
| REQ-S03 | .gitleaks.toml | test_up_fail_closed | conforme |
| REQ-I01 | event_json.cpp, store.py | UN-10, UN-11, UN-12, test_it01, test_it04 | conforme |
| REQ-C01 | hal.hpp, Dockerfile | UN-13, UN-14, test_st01, test_it04 | conforme |

Bilan : **19/19 conformes** au build #25. REQ-F05 est vérifiée en horloge simulée seulement.

# 8. Défauts injectés et incidents

Campagne du 14/12/2026, job Jenkins `accessnodes`. Chaque défaut a été poussé sur une branche `defaut/*`
(jamais fusionnée) ; Jenkins l'a construit et a refusé la livraison. Les heures sont en UTC.

![Jenkins, builds rouges 26 à 29 puis verts](../evidence/captures/03-jenkins-defauts-rouges.png){width=100%}

*Les builds #26 à #29 (défauts injectés) échouent en 15 à 20 s ; les builds #30 à #32, après correction, réussissent.*

## 8.1 FI-J01 — Badge révoqué accepté (défaut fonctionnel)

| Champ | Contenu |
|---|---|
| Date, build, commit | 14/12/2026, build **#26**, `9295ad4` (`defaut/1-badge-revoque-accepte`) |
| Étape en échec | Tests et analyses → « C++ : build, tests, couverture » |
| Exigences | REQ-F02, REQ-F03 (risque R-04) |
| Symptôme | 3 tests sur 20 échouent : UN-03, UN-15, SIM-01 |
| Analyse | Erreur : contrôle jugé inutile et supprimé. Défaut : ligne `BADGE_REVOKED` absente de `access_node.cpp`. Défaillance : un badge révoqué ouvre la porte |
| Correction | commit `cdd0696` (annulation de la modification) |
| Test de non-régression | UN-03, UN-15, SIM-01 |
| Retour au vert | build **#30** : SUCCESS, staging et traçabilité 19/19 |

## 8.2 FI-J02 — Empreinte cryptographique faible (défaut de sécurité)

| Champ | Contenu |
|---|---|
| Date, build, commit | 14/12/2026, build **#29**, `aed4a8a` (`defaut/2-empreinte-faible-md5`) |
| Étape en échec | Tests et analyses → « Analyse statique + SAST/SCA » (bandit B324, sévérité HIGH) |
| Exigences | REQ-F07, REQ-S03 (risque R-07) |
| Symptôme | les tests passent (31/31, 20/20), seul le SAST bloque |
| Analyse | Erreur : choix d'une fonction de hachage obsolète. Défaut : `hashlib.md5` au lieu d'HMAC-SHA-256 dans `store.pseudonymize`. Défaillance possible : pseudonymes attaquables |
| Correction | commit `b8df0ae` (retour à HMAC-SHA-256) |
| Test de non-régression | bandit (bloquant), `test_up_badge_is_pseudonymized` |
| Retour au vert | build **#31** : SUCCESS, staging et traçabilité 19/19 |

Remarque : au premier essai (build #27, `32dfd05`), c'est ruff qui avait bloqué (import `hmac` devenu
inutile), avant que bandit ne s'exécute. L'import a été retiré pour vérifier le contrôle de sécurité.

## 8.3 FI-J03 — Porte non reverrouillée (régression)

| Champ | Contenu |
|---|---|
| Date, build, commit | 14/12/2026, build **#28**, `cb3a61b` (`defaut/3-regression-reverrouillage`) |
| Étape en échec | Tests et analyses → « C++ : build, tests, couverture » |
| Exigences | REQ-F04 (risque R-02) |
| Symptôme | 3 tests sur 20 échouent : UN-05, UN-13, UN-15 |
| Analyse | Erreur : condition de temporisation oubliée. Défaut : `nowMs >= unlockUntilMs_` supprimé. Défaillance : la gâche reste ouverte |
| Correction | commit `0417b90` (annulation de la modification) |
| Test de non-régression | UN-05, UN-13, UN-15 |
| Retour au vert | build **#32** : SUCCESS, staging et traçabilité 19/19 |

Dans les trois cas, les étapes suivantes (images, Trivy, SonarQube, paquet, staging, Nexus) ont été
**sautées** : aucun artefact défectueux n'a été livré.

## 8.4 Défauts réels corrigés pendant la réalisation

| Fiche | Défaut | Découvert par | Correctif |
|---|---|---|---|
| INC-04 | un `event_id` écrit en majuscules créait une seconde entrée du journal | nouveau test unitaire | UUID canonique |
| INC-05 | le nœud perdait ses derniers messages MQTT à l'arrêt (« Broken pipe » côté broker) | test d'intégration IT-04 | attente de l'accusé QoS 1 |
| INC-08 | l'alerte « rejets MQTT » ne se déclenchait jamais après un redémarrage de l'API | campagne d'alertes Grafana | séries de métriques créées à 0 au démarrage |
| — | décision `BADGE_MALFORMED` du nœud inconnue de la passerelle | revue de code | alignement sur `BADGE_INVALID` |
| — | clé SonarQube `accessnode` au lieu de `AccessNode` (builds #16 à #18 en échec) | analyse des logs Jenkins | clé corrigée |

# 9. Bilan critique et répartition du travail

## 9.1 Ce qui fonctionne

La chaîne construit, teste, analyse, déploie et refuse les versions défectueuses. Elle a aussi révélé de vrais
défauts : doublon dépendant de la casse, messages perdus à l'arrêt, alerte qui ne pouvait pas se déclencher.

## 9.2 Limites et risques résiduels

- Aucun matériel réel (HIL) : périodes et temps de la gâche vérifiés en simulation seulement.
- MQTT sans authentification ni TLS ; broker limité au poste local.
- Pseudonymisation : les entrées antérieures au 14/12 restent en clair ; la clé par défaut est le jeton administrateur.
- Jenkins : avis de sécurité sur le cœur 2.541.3 et certains plugins, Java 17 en fin de support, socket Docker monté.
- DAST (ZAP) et promotion manuelle, recommandés, non réalisés.
- Aucune exigence ne couvre un capteur de porte en erreur (NA-04, limite acceptée en revue) ; les énoncés ne sont
  pas rédigés avec « doit » et trois combinent deux actions (NA-03, reformulation reportée après v1.0).

## 9.3 Améliorations

Matériel cible, TLS MQTT, compte Nexus dédié, mise à jour de Jenkins, DAST, signature des images.

## 9.4 Répartition du travail

À compléter par le binôme avec ce que chacun a réellement fait (l'historique Git doit la confirmer).

| Membre | Travaux réalisés |
|---|---|
| Firas Khlifi | |
| Mhennia Belhadj Ammar | |

# 10. Annexes et références

## 10.1 Preuves

| Preuve | Emplacement |
|---|---|
| Pipeline | `Jenkinsfile` |
| Rapports bruts (JUnit, couverture, Trivy, Gitleaks, SBOM, traçabilité) | artefacts des builds Jenkins #25 et suivants |
| Campagne précédente (alertes, performance, injections locales) | `docs/evidence/2026-12-14/` |
| Fiches d'incident | `docs/validation/FICHES_INCIDENT.md` |
| Audit de conformité | `docs/AUDIT_CONFORMITE.md` |
| Sécurité et architecture | `docs/SECURITE.md`, `docs/ARCHITECTURE.md` |

## 10.2 Outils d'assistance et IA générative

L'équipe déclare avoir utilisé des outils d'IA générative : ChatGPT, puis Claude (Claude Code). Ils ont aidé au
diagnostic, à l'écriture de code, de tests, du pipeline et de la documentation, dont ce rapport. Les résultats
cités proviennent d'exécutions réelles. Chaque membre doit pouvoir expliquer l'ensemble.

## 10.3 Références

- ISTQB, *Certified Tester Foundation Level Syllabus*, v4.0.1, 2024.
- ISO/IEC/IEEE 29119 — *Software testing* ; ISO/IEC 25010 — modèle de qualité.
- Documentations officielles : Jenkins, Docker, SonarQube, Sonatype Nexus, Prometheus, Grafana,
  Eclipse Mosquitto, FastAPI, Trivy, Gitleaks, cppcheck, Ruff, Bandit.
