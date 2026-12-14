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

1. Introduction générale
2. Contexte et problématique
3. Cahier des charges
4. Analyse des exigences
5. Architecture et conception
6. Réalisation technique
7. Stratégie de tests
8. Intégration DevOps
9. Résultats de validation
10. Sécurité et supervision
11. Limites et améliorations
12. Conclusion générale
13. Annexes et références

</div>

# 1. Introduction générale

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

Ce rapport présente le contexte (chapitres 2 à 4), la conception et la réalisation (5 et 6), la
stratégie de tests et la chaîne DevOps (7 et 8), les résultats mesurés (9 et 10), puis les limites
(11). Toutes les valeurs citées proviennent d'exécutions réelles dont les traces sont archivées dans
le dépôt (`docs/evidence/`) ou dans Jenkins.

# 2. Contexte et problématique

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

# 3. Cahier des charges

Le cahier des charges du module impose notamment : un système cyberphysique avec au moins deux capteurs
et un actionneur, au moins 12 exigences vérifiables tracées jusqu'aux tests, au moins quatre techniques
ISTQB, des tests unitaires, d'intégration et système automatisés, une couverture d'au moins 80 % par
composant, un pipeline Jenkins déclaratif déclenché automatiquement, des rapports JUnit, une analyse
statique avec Quality Gate, Gitleaks et Trivy, la publication d'artefacts dans Nexus, un environnement
de staging avec smoke tests, une supervision Grafana (au moins quatre panneaux et deux alertes), trois
injections de défauts documentées, une analyse des risques et un dossier de validation.

Deux versions du référentiel d'exigences existent dans le projet :

| Version | Date | Contenu |
|---|---|---|
| Cahier des charges v1.0 | 27/10/2026 | 18 exigences ; déverrouillage 5 s, blocage LOCKOUT après 3 refus, état SAFE, UID hexadécimal, trame `{v,id,ts,seq,uid,decision}` |
| Référentiel révisé | 29/10/2026 | 19 exigences REQ-F01…REQ-C01 issues de la revue formelle (10 anomalies, dont 8 majeures) |

Le système a été implémenté et validé sur le **référentiel révisé**, issu de la revue d'exigences du
binôme. L'écart avec la v1.0 est documenté au chapitre 11.

# 4. Analyse des exigences

## 4.1 Référentiel

| ID | Prio | Énoncé (résumé) |
|---|---|---|
| REQ-F01 | P1 | Un seul événement par présentation ; lectures identiques ignorées pendant 1 s |
| REQ-F02 | P1 | Accès accordé seulement si le badge est dans la liste et actif |
| REQ-F03 | P1 | Refus des badges inconnus, révoqués ou malformés |
| REQ-F04 | P1 | Déverrouillage pendant 3,0 ± 0,2 s à compter de la décision |
| REQ-F05 | P1 | Lecture de l'état de la porte au moins toutes les 200 ms |
| REQ-F06 | P1 | Alerte si la porte reste ouverte strictement plus de 10 s ; annulée à la fermeture |
| REQ-F07 | P2 | Journal : identifiant unique, date UTC ISO 8601, décision, motif, badge pseudonymisé |
| REQ-F08 | P2 | Consultation et filtrage du journal par un administrateur authentifié |
| REQ-F09 | P2 | Métriques d'accès, de refus, d'erreurs et d'état du service |
| REQ-F10 | P1 | Rejet de tout message MQTT non conforme, serrure verrouillée, compteur d'erreurs |
| REQ-N01 | P1 | Décision en moins de 500 ms au 95e centile sur 1000 requêtes |
| REQ-N02 | P2 | Reprise du traitement après redémarrage de la passerelle en moins de 30 s |
| REQ-N03 | P2 | Déduplication par `event_id` ; une seule entrée par événement |
| REQ-N04 | P2 | Au moins quatre panneaux Grafana et deux alertes |
| REQ-S01 | P1 | Perte de communication : verrouillage logique maintenu |
| REQ-S02 | P1 | Journal réservé aux administrateurs authentifiés |
| REQ-S03 | P1 | Aucun mot de passe, clé ou jeton dans Git ni dans les logs |
| REQ-I01 | P1 | Message JSON v1 : `event_id` UUID, `badge_id`, `timestamp` UTC, `door_state` ; rejet si incomplet |
| REQ-C01 | P1 | Backend livré en image Docker ; logique embarquée séparée de la HAL |

Les 19 exigences couvrent les minimums du module : 10 fonctionnelles, 4 non fonctionnelles, 3 de
sûreté/sécurité, 1 d'interface, 1 contrainte.

## 4.2 Analyse des risques

Le registre des risques cote chaque risque par probabilité × impact (échelle 1 à 3). La rigueur de
test est proportionnée au score : score 9 → fuzzing et revue formelle ; score 6 → valeurs limites,
table de décision, transitions d'états ; score ≤ 4 → partitions et valeurs limites.

| ID | Risque | Exigences | Score | Tests principaux |
|---|---|---|---|---|
| R-01 | Badge inconnu accepté → intrusion | F02, F03, S02 | 6 | UN-01…UN-04, IT-04, INC-01 |
| R-02 | Panne réseau → serrure ouverte | S01, F04 | 6 | UN-08, UN-13, FI-02 |
| R-03 | Message MQTT malformé accepté | F10, I01 | 9 | 11 trames de fuzzing, IT-03, INC-07 |
| R-04 | Badge révoqué reste actif | F02, F03 | 6 | UN-03, INC-01 |
| R-05 | Porte non reverrouillée | F04 | 6 | UN-05, INC-03 |
| R-06 | Journal divulgué sans authentification | S02, F08 | 6 | matrice d'authentification, ST-02 |
| R-07 | Secret committé | S03 | 6 | Gitleaks, INC-02 |
| R-08 | Événements dupliqués ou perdus | N03, F07 | 4 | IT-02, INC-04, INC-05 |
| R-09 | Panne non détectée | F09, N04 | 4 | campagne d'alertes Grafana, INC-08 |
| R-10 | Délai de décision trop long | N01 | 2 | UN-16, PF-01…PF-03 |

# 5. Architecture et conception

## 5.1 Vue d'ensemble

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

## 5.2 Matériel simulé et HAL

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

## 5.3 Logique de décision

La décision suit la table de décision du §7.3 : format invalide → `BADGE_INVALID` ; lecture identique
à moins d'une seconde → ignorée ; badge inconnu → `BADGE_UNKNOWN` ; révoqué → `BADGE_REVOKED` ;
réseau indisponible → `NETWORK_UNAVAILABLE` ; sinon `ACCESS_GRANTED` et déverrouillage pendant 3 s.
La gâche se reverrouille à 3 s ou immédiatement en cas de perte de liaison ; l'alarme se déclenche si
la porte reste ouverte plus de 10 s.

## 5.4 Séquence d'un passage

1. Le contrôleur lit la porte et la liaison, met à jour l'état (`update`), puis interroge le lecteur.
2. `presentBadge` rend la décision ; le contrôleur commande la gâche et l'alarme.
3. L'événement est sérialisé (UUID v4, horodatage UTC) et publié en QoS 1 sur `accessnode/events` ;
   le publieur attend l'accusé de réception (PUBACK) du broker.
4. La passerelle valide le message, l'insère avec `INSERT OR IGNORE` (clé unique `event_id`), met à jour
   ses métriques ; un message invalide est compté comme rejeté sans interrompre le service.

## 5.5 Modèle de données et API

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

# 6. Réalisation technique

## 6.1 Organisation du dépôt

| Dossier | Contenu |
|---|---|
| `include/`, `src/` | nœud C++17 : HAL, contrôleur, logique, sérialisation, publieur MQTT, simulateur |
| `tests/test_access_node.cpp` | 16 cas de test unitaires UN-01…UN-16 |
| `backend/` | passerelle FastAPI, validation et stockage, tableau de bord, 29 tests |
| `node/Dockerfile`, `backend/Dockerfile` | images du nœud (avec MQTT) et de la passerelle |
| `tests/system/` | tests d'intégration, système, injection de défauts et performance |
| `ops/` | Mosquitto, Prometheus, Grafana provisionné, staging, récepteur d'alertes, image Jenkins |
| `Jenkinsfile`, `sonar-project.properties`, `ruff.toml`, `.gitleaks.toml` | chaîne CI/CD |
| `docs/` | état du projet, architecture, sécurité, dossier de validation, preuves |

## 6.2 Choix techniques

- **C++17 sans framework de test externe** : un petit exécutable de test enregistre chaque cas comme
  un test CTest distinct, ce qui produit un `<testcase>` JUnit par cas et évite tout téléchargement
  pendant le build.
- **Horloge injectée** (`nowMs`) : les durées de 1 s, 3 s et 10 s sont testées de façon déterministe,
  sans attente réelle.
- **SQLite** avec connexion ouverte et fermée par opération via un gestionnaire de contexte : le
  `with sqlite3.connect()` initial ne fermait pas les connexions (21 avertissements en CI).
- **Images durcies** : mises à jour de sécurité Debian au build, utilisateur non privilégié,
  `HEALTHCHECK`, dépendances de test exclues de l'image de production.
- **Supervision as code** : tableau de bord et règles d'alerte Grafana provisionnés depuis le dépôt
  et persistés sur un volume nommé.

## 6.3 Défauts réels corrigés pendant la réalisation

| Fiche | Défaut | Découvert par | Correctif |
|---|---|---|---|
| INC-04 | un `event_id` écrit en majuscules créait une seconde entrée du journal | nouveau test unitaire | UUID canonique |
| INC-05 | le nœud perdait ses derniers messages MQTT à l'arrêt (« Broken pipe » côté broker) | test d'intégration IT-04 | attente de l'accusé QoS 1 |
| INC-08 | l'alerte « rejets MQTT » ne se déclenchait jamais après un redémarrage de l'API | campagne d'alertes Grafana | séries de métriques créées à 0 au démarrage |
| — | décision `BADGE_MALFORMED` du nœud inconnue de la passerelle | revue de code | alignement sur `BADGE_INVALID` |
| — | clé SonarQube `accessnode` au lieu de `AccessNode` (builds #16 à #18 en échec) | analyse des logs Jenkins | clé corrigée |

# 7. Stratégie de tests

## 7.1 Niveaux

| Niveau | Cible | Outils | Environnement |
|---|---|---|---|
| Unitaire nœud | décision, contrôleur HAL, sérialisation | CTest, gcovr | Jenkins |
| Unitaire passerelle | validation, API, métriques, MQTT | pytest, pytest-cov | Jenkins |
| Intégration | nœud C++ → Mosquitto → passerelle → SQLite | pytest, conteneurs | staging |
| Système / smoke | environnement déployé | pytest, httpx | staging |
| Robustesse | coupure du broker, redémarrage, trames malformées, base indisponible | pytest + docker | staging |
| Performance | API, ingestion MQTT, bout en bout | pytest | staging |
| Statique | qualité et sécurité du code | cppcheck, ruff, bandit, pip-audit, SonarQube, Gitleaks, Trivy | Jenkins |

Doublures : HAL factice (`FakeReader`, `FakeDoor`, `FakeLock`, `FakeAlarm`, `FakeLink`), horloge
simulée, client MQTT simulé pour la passerelle, broker Mosquitto réel en conteneur pour l'intégration.

## 7.2 Techniques ISTQB

| Technique | Application |
|---|---|
| Partitions d'équivalence | badges actif / révoqué / inconnu / malformé ; trames valides / invalides (11 classes) ; jeton absent / faux / mal formé / valide |
| Valeurs limites | déverrouillage 2,8 / 2,999 / 3,0 / 3,2 s ; anti-rebond 999 / 1000 ms ; alarme 9,9 / 10,0 / 10,1 s ; longueur de badge 0 / 64 / 65 ; `limit` 0 / 1 / 1000 / 1001 |
| Table de décision | décision de `presentBadge` (6 règles, §7.3) |
| Transitions d'états | gâche verrouillée ↔ déverrouillée ; porte fermée ↔ ouverte ↔ alarme ; liaison active ↔ perdue |
| Estimation d'erreur / fuzzing | JSON tronqué, 10 000 accolades, UTF-8 invalide, injection SQL dans `badge_id` |

## 7.3 Table de décision

| Règle | Format valide | Doublon < 1 s | Connu | Actif | Réseau | Décision | Gâche |
|---|---|---|---|---|---|---|---|
| R1 | non | — | — | — | — | BADGE_INVALID | verrouillée |
| R2 | oui | oui | — | — | — | ignorée (pas d'événement) | inchangée |
| R3 | oui | non | non | — | — | BADGE_UNKNOWN | verrouillée |
| R4 | oui | non | oui | non | — | BADGE_REVOKED | verrouillée |
| R5 | oui | non | oui | oui | non | NETWORK_UNAVAILABLE | verrouillée |
| R6 | oui | non | oui | oui | oui | ACCESS_GRANTED | déverrouillée 3 s |

## 7.4 Critères

- Entrée : code compilé, environnement de test disponible.
- Sortie : 100 % des tests exécutés et réussis, couverture ≥ 80 % par composant, aucune anomalie
  majeure ouverte.
- Acceptation : toutes les portes du pipeline au vert sur le build livré ; aucune exigence sans test.

# 8. Intégration DevOps

## 8.1 Gestion de configuration

Le dépôt GitHub `FER-KHLIFI/devops` est la source unique. La branche `main` est stable ; les
évolutions passent par des branches (`feature/finalisation-ci`, `fix/alerte-rejets`) fusionnées par
Pull Request. Un modèle de Pull Request (`.github/pull_request_template.md`) porte la checklist de revue
(validation des entrées, états sûrs, gestion d'erreurs, absence de secret, lisibilité) ; la revue formelle
du code par le second membre du binôme reste à consigner. Les secrets restent dans les credentials Jenkins (`sonar-token`,
`nexus-creds`) ou dans un `.env` ignoré par Git.

## 8.2 Pipeline Jenkins

Le pipeline déclaratif `accessnodes` est versionné dans le `Jenkinsfile` et interroge GitHub toutes les
deux minutes (`pollSCM`), Jenkins étant local et injoignable par un webhook.

| # | Étape | Porte |
|---|---|---|
| 1 | Checkout | — |
| 2 | Build C++ (`-Wall -Wextra`) | échec de compilation = arrêt |
| 3 | Tests C++ + couverture | 100 % de réussite ; gcovr ≥ 80 % |
| 4 | Tests Python + couverture | 100 % de réussite ; pytest-cov ≥ 80 % ; `ResourceWarning` = erreur |
| 5 | Analyse statique | ruff, bandit (HIGH), cppcheck bloquants ; pip-audit en avertissement |
| 6 | Gitleaks | 0 fuite |
| 7 | Construction des images | build de l'image nœud = recompilation + CTest |
| 8 | Trivy | CRITICAL corrigeable = échec ; HIGH corrigeable = échec si `FAIL_ON_TRIVY` ; rapport complet archivé |
| 9 | SonarQube | analyse du projet `AccessNode` |
| 10 | Quality Gate | statut lu par l'API ; tout statut autre que OK = échec |
| 11 | Package | binaire du nœud, passerelle, sources, manifeste, `SHA256SUMS`, version `0.5.0-b<build>` |
| 12 | Déploiement staging | broker + API, santé ≤ 30 s |
| 13 | Tests système | 11 tests (intégration, système, défauts, performance) |
| 14 | Publication Nexus | dépôt `accessnode-raw`, téléchargement et `sha256sum -c` |

Les rapports (JUnit, couverture, Trivy, Gitleaks, analyses statiques, performance) sont archivés à
chaque build.

## 8.3 Diagnostic de l'intégration SonarQube

Les builds #16 à #18 échouaient avec « You're not authorized to analyze this project or the project
doesn't exist ». L'analyse des logs a montré `Failed to load settings with NOT_FOUND` pour la clé
`accessnode`, alors que le projet existant porte la clé `AccessNode` (les clés sont sensibles à la
casse) et que le token est un *Project Analysis Token* lié à ce projet. La clé a été corrigée sans
recréer ni le projet ni le token : au build #19, « ANALYSIS SUCCESSFUL ». L'étape Quality Gate
initiale reposait sur `waitForQualityGate`, qui exige un plugin Jenkins absent ; elle a été remplacée
par une interrogation de l'API Web de SonarQube, sans assouplir la porte. Les builds #19 et #20 ont ensuite
révélé un problème d'emplacement et de droits du fichier `report-task.txt` (scanner en uid 1000, workspace
appartenant à root), corrigé en le copiant hors du conteneur du scanner. Au build #21 (14/12), le Quality Gate
est **OK** (`new_violations` = 0), résultat confirmé au build #22. La porte par défaut de ce projet ne porte
ici que sur les nouvelles violations.

## 8.4 Publication Nexus

Les artefacts sont publiés dans le dépôt brut `accessnode-raw` sous `accessnode/<version>/`. Le pipeline
retélécharge chaque fichier depuis Nexus et vérifie les empreintes SHA-256, puis extrait le binaire
pour en vérifier la réutilisabilité. La publication n'intervient qu'après la réussite des tests système.

Au build #22 (14/12), les six fichiers de la version `0.5.0-b22` ont été publiés (HTTP 201), retéléchargés
puis vérifiés par `sha256sum -c` (`OK`).

# 9. Résultats de validation

## 9.1 Tests

| Catégorie | Résultat |
|---|---|
| Tests unitaires C++ | 16/16, couverture lignes 98 % (85/86) |
| Tests unitaires Python | 29/29, couverture 100 % (`main.py`, `store.py`) |
| Intégration, système, défauts, performance (staging) | 11/11 |
| Analyse statique | cppcheck 0, ruff 0, bandit 0, pip-audit 0 vulnérabilité |
| Gitleaks | 0 fuite sur l'historique |
| SonarQube | analyse réussie, Quality Gate OK (builds #21 et #22) |
| Nexus | version `0.5.0-b22` publiée et vérifiée (build #22) |

## 9.2 Performance

Mesures du 14/12/2026 sur Docker Desktop (Windows, 12 CPU), environnement de staging.

| Mesure | Échantillon | p50 | p95 | p99 | Autres |
|---|---|---|---|---|---|
| Latence de décision du nœud | 1000 décisions | < 0,01 ms | < 0,01 ms | < 0,01 ms | — |
| Latence API (`/events`, `/stats`) | 1000 requêtes | 2,58 ms | 3,99 ms | 5,62 ms | 370,6 req/s, 0 erreur |
| Ingestion MQTT | 1000 événements | — | — | — | 1000/1000 stockés, 234,6 évén./s, 0 rejet |
| Bout en bout MQTT → API | 200 événements | 7,08 ms | 14,33 ms | 15,35 ms | max 23,11 ms |
| Redémarrage de l'API | 1 | — | — | — | santé en 1,37 s, journal conservé |

REQ-N01 (p95 < 500 ms) et REQ-N02 (< 30 s) sont satisfaites avec une marge importante. Ces valeurs
sont des ordres de grandeur d'un poste de développement sans charge concurrente.

## 9.3 Injections de défauts

| Fiche | Défaut injecté | Exigence | Détection | Résultat |
|---|---|---|---|---|
| INC-01 | contrôle de révocation supprimé (scénario 1) | F02/F03 | tests C++ : UN-03, UN-15 échouent | détecté |
| INC-02 | clé d'accès en dur dans une configuration | S03 | Gitleaks : 1 fuite, code retour 1 | détecté |
| INC-03 | reverrouillage automatique supprimé | F04 | UN-05, UN-13, UN-15 échouent | détecté |
| INC-06 | seuil d'alarme porte 10 s → 20 s (scénario 3) | F06 | UN-07, UN-13, UN-15 échouent | détecté |
| INC-07 | contrôle de la décision désactivé dans la passerelle | F10 | 2 tests Python échouent | détecté |
| FI-02 | broker MQTT arrêté puis relancé (scénario 2) | S01/N02 | métrique + alerte Grafana | détection 0,22 s ; reconnexion 0,82 s |
| FI-03 | conteneur API redémarré | N02 | tests système | santé en 1,37 s |

Les mutations ont été injectées dans un clone jetable, jamais dans le dépôt.

## 9.4 Traçabilité

Sur les 19 exigences : **17 conformes, 2 partielles, 0 non couverte**. REQ-F05 (périodicité de
200 ms) dépend de l'intégration matérielle et REQ-F07 n'inclut pas la pseudonymisation du badge. La
matrice complète figure dans `docs/validation/DOSSIER_VALIDATION.md`.

# 10. Sécurité et supervision

## 10.1 Sécurité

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

## 10.2 Supervision

Le tableau de bord « AccessNode - Supervision » comporte sept panneaux : état du backend, connexion
MQTT, messages enregistrés, décisions d'accès, rejets et erreurs, latence d'ingestion p95, temps depuis
le dernier événement. Trois règles d'alerte sont provisionnées, avec notification par webhook :

| Alerte | Condition | Test du 14/12/2026 |
|---|---|---|
| Backend indisponible | `up{job="accessnode"} < 1` pendant 1 min | API arrêtée : *firing* en 120 s, notification reçue, retour à la normale 55 s après redémarrage |
| Liaison MQTT perdue | `accessnode_mqtt_connected < 1` pendant 1 min | broker arrêté : *firing* en 115 s, notification reçue, retour à la normale en 55 s |
| Erreurs et rejets MQTT | `increase(rejected|error [5m]) > 0` | ne s'est pas déclenchée → défaut INC-08 corrigé ; retest (build #22) : *firing* 51 s après une trame invalide |

# 11. Limites et améliorations

- **Référentiel** : les fonctions du cahier des charges v1.0 non retenues (blocage après trois refus,
  état SAFE après trois lectures de porte en erreur ou une liaison perdue plus de 60 s, trame avec
  numéro de séquence) constituent les évolutions prioritaires ; l'architecture HAL permet de les
  ajouter dans `AccessNode` et `AccessController` sans toucher au matériel.
- **Pseudonymisation** du badge dans le journal (REQ-F07) : à implémenter par un HMAC à clé secrète.
- **Analyse C++ dans SonarQube** : l'édition locale n'analyse pas le C++ ; le code C++ est contrôlé
  par cppcheck et gcovr dans le pipeline.
- **Sécurité de la plateforme** : mise à jour de Jenkins, de Java et des plugins, compte Nexus dédié au déploiement,
  suppression du mode `privileged`, broker MQTT avec authentification et TLS.
- **Banc matériel (HIL)** : la périodicité de lecture de 200 ms et les temps réels de la gâche ne
  peuvent être validés qu'avec un matériel cible.
- **DAST** (OWASP ZAP) et promotion manuelle vers une release, recommandés par le cahier des charges,
  ne sont pas réalisés.

# 12. Conclusion générale

AccessNode réunit un nœud embarqué simulé à deux capteurs et deux actionneurs, une passerelle sécurisée
et une supervision, livrés par une chaîne Jenkins qui construit, teste, analyse, déploie en staging et
publie des artefacts vérifiés. La démarche a produit des résultats mesurables : 56 tests automatisés à
quatre niveaux, une couverture de 98 % (C++) et 100 % (Python), une traçabilité complète des
19 exigences, sept défauts injectés tous détectés, et des performances très en deçà des seuils.

Le résultat le plus instructif est que la chaîne a trouvé de vrais défauts que les tests initiaux ne
voyaient pas : un doublon de journal dépendant de la casse, des messages perdus à l'arrêt du nœud et une
alerte qui ne pouvait jamais se déclencher. C'est précisément l'objectif d'une démarche de test et de
validation : rendre visibles les défaillances avant qu'elles n'atteignent un système réel.

# 13. Annexes et références

## 13.1 Preuves (dépôt)

| Preuve | Emplacement |
|---|---|
| Audit initial | `docs/ETAT_PROJET.md` |
| Dossier de validation et matrice de traçabilité | `docs/validation/DOSSIER_VALIDATION.md` |
| Résultats des tests système (JUnit) | `docs/evidence/2026-12-14/system-tests-junit.xml` |
| Performance | `docs/evidence/2026-12-14/perf-report.json` |
| Injections de défauts | `docs/evidence/2026-12-14/inject.log`, `inc02.log`, `fault-injection.json` |
| Alertes Grafana | `docs/evidence/2026-12-14/grafana-alerts.json`, `grafana-alerts.log` |
| Sécurité | `docs/SECURITE.md` |
| Architecture | `docs/ARCHITECTURE.md` |
| Builds Jenkins | job `accessnodes`, builds #19 et suivants (artefacts archivés) |

## 13.2 Outils d'assistance

Conformément aux règles du module, l'équipe déclare avoir utilisé des outils d'IA générative
(ChatGPT, puis Claude) pour l'aide au diagnostic, à l'écriture de code, de tests et de documentation.
Les résultats ont été exécutés et vérifiés ; les valeurs rapportées proviennent des exécutions réelles.

## 13.3 Références

- ISTQB, *Certified Tester Foundation Level Syllabus*, v4.0.1, 2024.
- ISO/IEC/IEEE 29119 — *Software testing* ; ISO/IEC 25010 — modèle de qualité.
- Documentations officielles : Jenkins, Docker, SonarQube, Sonatype Nexus, Prometheus, Grafana,
  Eclipse Mosquitto, FastAPI, Trivy, Gitleaks, cppcheck, Ruff, Bandit.
