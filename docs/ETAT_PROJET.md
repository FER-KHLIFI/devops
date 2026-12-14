# État du projet AccessNode — audit du 14/12/2026

Audit réalisé sur le dépôt `https://github.com/FER-KHLIFI/devops.git`, branche `main`,
commit `7bf693f` (« Use a Python venv in CI… »). La copie locale
`Desktop\AccessNode_phase4_accelere\AccessNode_phase4_accelere` est au même commit
(seule différence non commitée : port SonarQube 9000 → 9001 dans `docs/CI-CD.md`, reportée ici).

Légende : **[V]** vérifié pendant l'audit (commande, log ou fichier) · **[H]** hypothèse à confirmer.

## 1. Réalisé et vérifié

| Élément | Preuve |
|---|---|
| Cœur C++17 (`AccessNode`) : badge actif / révoqué / inconnu / malformé, anti-rebond 1 s, déverrouillage 3 s, alarme porte > 10 s, refus si réseau indisponible | [V] `src/access_node.cpp`, `tests/test_access_node.cpp` |
| Publication MQTT C++ (libmosquitto, QoS 1, UUID v4, horodatage UTC) | [V] `src/mqtt_publisher.cpp` (option CMake `ACCESSNODE_WITH_MQTT`) |
| Backend FastAPI : `/`, `/health`, `/events`, `/stats`, `/dashboard`, `/metrics` ; validation stricte du JSON ; déduplication `INSERT OR IGNORE` sur `event_id` | [V] `backend/main.py`, `backend/store.py` |
| Métriques Prometheus `accessnode_mqtt_messages_total{result}` et `accessnode_access_decisions_total{decision}` | [V] code |
| Pipeline Jenkins déclaratif `accessnodes` (Checkout, Build C++, Tests + couverture, Gitleaks, Trivy, Sonar, Quality Gate, Package, Nexus) | [V] `Jenkinsfile`, API Jenkins |
| Build #17 (01/12/2026, 13:36 UTC) : CTest 1/1 OK, couverture `access_node.cpp` 97 % (32/33), pytest 8/8 OK, couverture Python 90,7 %, Gitleaks « 8 commits scanned, no leaks found » | [V] console du build #17 |
| Trivy image `accessnode-api:17` : 54 HIGH, 0 CRITICAL | [V] console du build #17 |
| Deux règles d'alerte Grafana enregistrées (« Backend indisponible », « Erreurs et rejets MQTT ») | [V] base `grafana.db` sauvegardée |
| Pile Docker : Jenkins 2.541.3, SonarQube 26.11 (UP), Nexus (status 200), Mosquitto, API, Prometheus, Grafana | [V] `docker ps`, API de statut |

## 2. Partiellement réalisé

| Élément | Constat |
|---|---|
| Pipeline Jenkins | Dernier succès : #15 (01/12). #16, #17 (01/12) et #18 (14/12, 11:32, ENABLE_SONAR et ENABLE_NEXUS cochés) échouent à l'étape SonarQube ; Package et Publish Nexus n'ont donc jamais tourné avec Nexus activé. Aucun déclencheur automatique (`<triggers/>` vide) → pas d'intégration continue « à chaque push ». |
| Rapports JUnit | Fichiers `cpp-results.xml` / `python-results.xml` produits et archivés, mais **le plugin JUnit n'est pas installé** : aucun rapport de test publié dans Jenkins. |
| Quality Gate | L'étape utilise `waitForQualityGate`, qui exige le plugin SonarQube Scanner **absent** de Jenkins → l'étape échouerait même après correction du token. |
| Trivy | `fs` force `--exit-code 0` ; `image` dépend de `FAIL_ON_TRIVY` (faux par défaut) → aucune politique de seuil effective. Seule `libzstd1` a un correctif disponible ; le reste est « affected » / « fix_deferred » (Debian 13). |
| Couverture | Mesurée uniquement sur `src/access_node.cpp` et le backend. `main.cpp`, `mqtt_publisher.cpp` non couverts (pas de test). |
| Protection API | `X-Admin-Token` appliqué à `/events` et `/stats` **seulement si** `ACCESSNODE_ADMIN_TOKEN` est défini ; sinon accès libre. Comparaison non constante en temps. Le dashboard n'envoie pas de jeton → il casse dès que le jeton est activé. |
| Grafana | Les 2 alertes existent mais **aucun tableau de bord n'est enregistré** (table `dashboard` vide). Les données Grafana sont dans la couche du conteneur (aucun volume) : une recréation du conteneur les perdrait. Pas de provisioning versionné. |
| Exigences / traçabilité | Documents Word existants (journal de revue, matrice v0, plan de test, registre des risques) dans `Downloads`, pas dans le dépôt ; statuts « à concevoir ». |

## 3. Manquant

- Tests d'intégration automatisés (C++ → Mosquitto → API → SQLite) et tests système / smoke tests sur un staging.
- Environnement de staging déployé par le pipeline.
- Campagne d'injection de défauts (3 fiches d'incident) et tests de performance mesurés.
- Analyse statique C++/Python (cppcheck, ruff/flake8, Bandit, pip-audit) — exigée par le cahier des charges §7.2.
- Tableau de bord Grafana (≥ 4 panneaux) versionné ; test de déclenchement réel des alertes et des notifications.
- Publication Nexus jamais réussie (aucun build avec `ENABLE_NEXUS` vert).
- Sécurité Jenkins : `whoAmI` = `anonymous`, accès complet anonyme ; credential Nexus = compte `admin`.
- Branches `develop` / `feature/*`, Pull Requests et revues de code formelles (historique : 8 commits directs sur `main`, un seul auteur).
- Tag `v1.0`, rapport PDF, présentation, guide de démonstration.

## 4. Problèmes détectés

| # | Gravité | Problème | Fichier |
|---|---|---|---|
| P1 | Bloquant | SonarQube : « not authorized… or the project doesn't exist ». Le scanner cherche la clé `accessnode` (NOT_FOUND). Le token est un *Project Analysis Token* rattaché au projet affiché « AccessNode » : **[H]** la clé réelle du projet est probablement différente (`AccessNode` ≠ `accessnode`, les clés sont sensibles à la casse). | `sonar-project.properties` |
| P2 | Bloquant | `waitForQualityGate` sans plugin SonarQube. | `Jenkinsfile` |
| P3 | Majeur | Connexions SQLite jamais fermées (`with sqlite3.connect()` valide la transaction mais ne ferme pas) → 21 `ResourceWarning` en CI. | `backend/store.py` |
| P4 | Majeur | Incohérence C++ / backend : le nœud émet `BADGE_MALFORMED`, le backend n'accepte que `BADGE_INVALID`. | `src/access_node.cpp` |
| P5 | Majeur | Jeton admin optionnel (API ouverte par défaut), comparaison non constante, dashboard incompatible avec le jeton. | `backend/main.py`, `dashboard.html` |
| P6 | Majeur | Données Grafana non persistantes ; tableau de bord absent. | `docker-compose.yml` |
| P7 | Majeur | Jenkins sans authentification ; Docker socket monté dans un conteneur `privileged` en root. | `docker-compose.devops.yml` |
| P8 | Moyen | Image backend : 54 HIGH (Debian), `pytest`/`httpx` installés dans l'image de production, exécution en root. | `backend/Dockerfile`, `requirements.txt` |
| P9 | Moyen | Pas de déclencheur SCM, pas de rapport JUnit publié. | `Jenkinsfile`, Jenkins |
| P11 | Majeur | Déduplication contournable : un même `event_id` écrit en majuscules créait une 2e entrée (reproduit sur `7bf693f` par le test `test_up_extra_fields_ignored_and_dedup_case_insensitive_uuid`). Corrigé : normalisation canonique de l'UUID (INC-04). | `backend/store.py` |
| P10 | Moyen | Écart entre le cahier des charges v1.0 (27/10) et le référentiel révisé à 19 exigences (journal de revue du 29/10) appliqué par le code (voir §6). | documentation |

## 5. Priorités

1. Corriger P3, P4, P5 (code) et P2, P9 (Jenkinsfile) ; relancer les tests.
2. SonarQube (P1) : confirmer la clé réelle du projet, aligner `sonar.projectKey`, analyser, Quality Gate par API.
3. Nexus : vérifier `accessnode-raw`, publier un artefact versionné, vérifier le téléchargement et l'empreinte SHA-256.
4. Durcissement de l'image (P8), politique Trivy explicite.
5. Tests d'intégration, système, robustesse, performance, injections de défauts ; staging + smoke tests.
6. Grafana provisionné (tableau de bord + alertes versionnés, volume persistant) ; sécurisation de Jenkins (P7).
7. Documentation, traçabilité, rapport, présentation.

## 6. Référentiel d'exigences : point à trancher

Deux référentiels coexistent :

- **Cahier des charges v1.0 (27/10/2026)** — 18 exigences EF/ENF/EI/C : déverrouillage 5 s, blocage
  LOCKOUT après 3 refus en 60 s, état SAFE (capteur de porte défaillant ou liaison perdue > 60 s),
  UID de 8 caractères hexadécimaux, trame `{"v","id","ts","seq","uid","decision"}` sur
  `access/<id>/events`, décisions `GRANTED|DENIED|LOCKOUT`, `GET /api/v1/events` avec jeton Bearer,
  HAL séparée, simulateur Python.
- **Référentiel révisé (journal de revue du 29/10/2026)** — 19 exigences REQ-F01…REQ-C01 :
  déverrouillage 3,0 ± 0,2 s, alarme porte > 10 s, JSON v1 avec `event_id` UUID / `badge_id` /
  `timestamp` ISO 8601 / `door_state`, déduplication par `event_id`, p95 < 500 ms, redémarrage < 30 s.

Le code actuel implémente le **référentiel révisé**. Le journal indique que ces reformulations
attendent la validation de l'encadrant. Le choix conditionne la suite (voir message au binôme).

## 7. Avancement au 14/12/2026 (branche locale `feature/finalisation-ci`, non poussée)

| Correction | Vérification |
|---|---|
| P3 fuite SQLite corrigée (`contextmanager` qui ferme la connexion) | pytest avec `error::ResourceWarning` : 0 avertissement |
| P4 décision `BADGE_INVALID` alignée ; badge invalide publié sous `INVALID` | test C++ UN-10 |
| P5 jeton admin obligatoire (fail closed 503), `hmac.compare_digest`, `Bearer` accepté, dashboard avec champ jeton | tests UP-06, UP-09 |
| P11 déduplication insensible à la casse de l'UUID | test rouge sur `7bf693f`, vert après correction |
| HAL (`include/hal.hpp`) : 2 capteurs (lecteur RFID, contact de porte), 2 actionneurs (gâche, alarme), `AccessController` | tests UN-13, UN-14 |
| Sérialisation MQTT extraite (`event_json.cpp`), testable sans libmosquitto ; hôte/port MQTT configurables ; statut `online/offline` avec Last Will | tests UN-10 à UN-12, image `accessnode-node` compilée avec MQTT |
| Tests C++ : 16 cas CTest nommés UN-01…UN-16 | 16/16 OK, couverture 98 % (86 lignes, 85 exécutées) |
| Tests Python : 28 tests (dont 11 trames malformées) | 28/28 OK, couverture 100 % (`main.py`, `store.py`) |
| Image backend : mises à jour Debian, `setuptools` corrigé, utilisateur non root, HEALTHCHECK, dépendances de test retirées | Trivy : 48 HIGH, 0 CRITICAL, 0 corrigeable restant hors `setuptools` du Python de base |

## 8. État après les Pull Requests 1 à 3 (14/12/2026)

| Point | Résultat vérifié |
|---|---|
| Intégration continue | builds #20 et #21 déclenchés automatiquement par `pollSCM` après fusion |
| SonarQube | Quality Gate **OK** aux builds #21 et #22 (`new_violations` = 0) |
| Nexus | build #22 : version `0.5.0-b22` publiée (6 fichiers) puis vérifiée par `sha256sum -c` |
| Staging | 11/11 tests système dans Jenkins |
| Sécurité Jenkins | authentification activée, accès anonyme et inscription refusés |
| Restant | mises à jour Jenkins/plugins, plugin JUnit, compte Nexus dédié, revue de code consignée, captures d'écran |

