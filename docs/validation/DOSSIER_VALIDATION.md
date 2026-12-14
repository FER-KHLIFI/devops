# Dossier de validation — AccessNode

Version 0.5.0 · campagne du 14/12/2026 · branche `feature/finalisation-ci`.
Toutes les valeurs ci-dessous proviennent d'exécutions réelles ; les fichiers de preuve sont dans
[`docs/evidence/2026-12-14/`](../evidence/2026-12-14/). Les résultats du pipeline Jenkins seront ajoutés
(numéro de build) après publication sur GitHub.

## 1. Référentiel d'exigences retenu

Référence : **référentiel révisé à 19 exigences** du journal de revue d'exigences du 29/10/2026
(reformulations AN-01 à AN-10), que le code implémente. Le cahier des charges v1.0 du 27/10/2026
(18 exigences : LOCKOUT, état SAFE, UID hexadécimal, déverrouillage 5 s) en diffère ; l'écart est
expliqué au §8 et doit être validé par l'encadrante.

| ID | Prio | Catégorie | Énoncé (résumé) |
|---|---|---|---|
| REQ-F01 | P1 | EF | Un seul événement par présentation ; lectures identiques ignorées pendant 1 s |
| REQ-F02 | P1 | EF | Accès accordé seulement si le badge est dans la liste et actif |
| REQ-F03 | P1 | EF | Refus des badges inconnus, révoqués ou malformés |
| REQ-F04 | P1 | EF | Déverrouillage 3,0 ± 0,2 s à partir de la décision |
| REQ-F05 | P1 | EF | Lecture de l'état de porte au moins toutes les 200 ms |
| REQ-F06 | P1 | EF | Alerte si porte ouverte strictement > 10 s, annulée à la fermeture |
| REQ-F07 | P2 | EF | Journal : identifiant unique, date UTC ISO 8601, décision, motif, badge pseudonymisé |
| REQ-F08 | P2 | EF | Consultation et filtrage du journal par un administrateur authentifié |
| REQ-F09 | P2 | EF | Métriques d'accès, refus, erreurs et état du service |
| REQ-F10 | P1 | EF | Rejet des messages MQTT non conformes, serrure verrouillée, compteur d'erreurs |
| REQ-N01 | P1 | ENF Performance | Décision p95 < 500 ms sur 1000 requêtes |
| REQ-N02 | P2 | ENF Fiabilité | Reprise après redémarrage de la passerelle < 30 s |
| REQ-N03 | P2 | ENF Fiabilité | Déduplication par `event_id` |
| REQ-N04 | P2 | ENF Observabilité | ≥ 4 panneaux Grafana et ≥ 2 alertes |
| REQ-S01 | P1 | ENF Sûreté | Perte de communication : verrouillage logique maintenu |
| REQ-S02 | P1 | ENF Sécurité | Journal réservé aux administrateurs authentifiés |
| REQ-S03 | P1 | ENF Sécurité | Aucun secret dans Git ni dans les logs |
| REQ-I01 | P1 | EI | JSON v1 : `event_id` UUID, `badge_id`, `timestamp` UTC, `door_state`, rejet si incomplet |
| REQ-C01 | P1 | C | Backend livré en image Docker ; logique embarquée séparée de la HAL |

## 2. Niveaux et outils de test

| Niveau | Cible | Outil | Nombre | Résultat (14/12) |
|---|---|---|---|---|
| Unitaire nœud | `access_node.cpp`, `access_controller.cpp`, `event_json.cpp` | CTest (16 cas UN-01…UN-16), gcovr | 16 | 16/16 OK, couverture lignes **98 %** (85/86) |
| Unitaire passerelle | `main.py`, `store.py` | pytest, pytest-cov | 29 (dont 11 trames paramétrées) | 29/29 OK, couverture **100 %** |
| Intégration | nœud C++ → Mosquitto → API → SQLite | pytest + conteneurs | 4 (IT-01…IT-04) | 4/4 OK |
| Système / smoke | staging déployé (`ops/staging/deploy.sh`) | pytest, httpx, docker | 2 (ST-01, ST-02) | 2/2 OK |
| Robustesse / injection | broker coupé, API redémarrée | pytest + docker stop/start | 2 (FI-02, FI-03) | 2/2 OK |
| Performance | API, ingestion MQTT, bout en bout | pytest | 3 (PF-01…PF-03) + UN-16 | 4/4 OK |
| Statique | C++ / Python / dépendances / secrets | cppcheck, ruff, bandit, pip-audit, Gitleaks, Trivy, SonarQube | — | voir §6 |

Preuves : `system-tests-junit.xml`, `perf-report.json`, `fault-injection.json`.

## 3. Techniques ISTQB appliquées

| Technique | Application | Tests |
|---|---|---|
| Partitions d'équivalence | badge actif / révoqué / inconnu / malformé ; trame valide / JSON invalide / champ manquant / type faux / valeur hors énumération ; jeton absent / faux / mal formé / valide | UN-01…UN-04, `test_up_malformed_frames_rejected[*]`, `test_up_auth_matrix` |
| Valeurs limites | déverrouillage 2,8 / 2,999 / 3,0 / 3,2 s ; anti-rebond 999 / 1000 ms ; alarme 9,9 / 10,0 / 10,1 s ; longueur du badge 0 / 64 / 65 ; `limit` 0 / 1 / 1000 / 1001 | UN-04, UN-05, UN-06, UN-07, `test_up_limit_boundaries_and_order` |
| Table de décision | `presentBadge` : (format valide ?, doublon < 1 s ?, connu ?, actif ?, réseau OK ?) → décision | §3.1 ci-dessous, UN-01…UN-08 |
| Transitions d'états | gâche LOCKED ↔ UNLOCKED, porte CLOSED ↔ OPEN ↔ ALARME, liaison UP ↔ DOWN | UN-07, UN-08, UN-13, UN-14, FI-02 |
| Estimation d'erreur / fuzzing | JSON tronqué, imbrication profonde (10 000 `{`), UTF-8 invalide, injection SQL dans `badge_id` | `test_up_malformed_frames_rejected`, IT-03 |

### 3.1 Table de décision de `presentBadge`

| Règle | Format valide | Doublon < 1 s | Badge connu | Actif | Réseau OK | Décision | Gâche | Test |
|---|---|---|---|---|---|---|---|---|
| R1 | Non | — | — | — | — | BADGE_INVALID (badge publié `INVALID`) | Verrouillée | UN-04 |
| R2 | Oui | Oui | — | — | — | DUPLICATE_IGNORED (aucun événement) | inchangée | UN-06 |
| R3 | Oui | Non | Non | — | — | BADGE_UNKNOWN | Verrouillée | UN-02 |
| R4 | Oui | Non | Oui | Non | — | BADGE_REVOKED | Verrouillée | UN-03 |
| R5 | Oui | Non | Oui | Oui | Non | NETWORK_UNAVAILABLE | Verrouillée | UN-08 |
| R6 | Oui | Non | Oui | Oui | Oui | ACCESS_GRANTED | Déverrouillée 3 s | UN-01, UN-05 |

## 4. Matrice de traçabilité exigences → code → tests → résultats

| Exigence | Code | Tests | Résultat | Verdict |
|---|---|---|---|---|
| REQ-F01 | `access_node.cpp` (`lastSeen_`) | UN-06, UN-09, IT-02 | OK ; 100 événements rejoués 2 fois → 101 enregistrements | Conforme |
| REQ-F02 | `access_node.cpp` | UN-01, UN-03, UN-15, IT-04, INC-01 | OK ; mutation « révocation supprimée » détectée | Conforme |
| REQ-F03 | `access_node.cpp` | UN-02, UN-03, UN-04, IT-04 | OK | Conforme |
| REQ-F04 | `access_node.cpp` (`unlockUntilMs_`) | UN-05, UN-13, INC-03 | OK ; mutation « reverrouillage supprimé » détectée | Conforme |
| REQ-F05 | `access_controller.cpp` (`tick`) | UN-13, UN-14 | La porte est lue à chaque itération de la boucle ; la période de 200 ms dépend de l'intégration matérielle (non mesurable en simulation) | **Partiel** |
| REQ-F06 | `access_node.cpp` (`doorOpenFromMs_`) | UN-07, UN-13, INC-06 | OK ; mutation « seuil 20 s » détectée | Conforme |
| REQ-F07 | `store.py`, `event_json.cpp` | `test_insert_and_deduplicate`, UN-10, UN-11, IT-01 | identifiant UUID, UTC ISO 8601 et décision vérifiés ; **badge stocké en clair (pas de pseudonymisation)** | **Partiel** |
| REQ-F08 | `main.py` (`/events`, `/stats`) | `test_fetch_filter_and_home`, `test_up_limit_boundaries_and_order`, ST-02 | OK | Conforme |
| REQ-F09 | `main.py` (métriques) | `test_up_metrics_counters`, ST-01, tableau de bord Grafana | OK | Conforme |
| REQ-F10 | `store.validate_event`, `main.on_message` | 11 trames `test_up_malformed_frames_rejected`, `test_bad_json_rejected`, IT-03, INC-07 | OK ; mutation « décision non contrôlée » détectée | Conforme |
| REQ-N01 | — | UN-16, PF-01, PF-03 | p95 API **3,99 ms** ; p95 bout en bout **14,33 ms** | Conforme |
| REQ-N02 | `main.py` (`connect_async`), Dockerfile HEALTHCHECK | FI-03, ST-01, `test_up_database_unavailable_counted_as_error` | redémarrage → santé en **1,37 s** | Conforme |
| REQ-N03 | `store.py` (`INSERT OR IGNORE`, UUID canonique) | `test_insert_and_deduplicate`, `test_up_extra_fields…`, IT-02, INC-04 | OK après correction INC-04 | Conforme |
| REQ-N04 | `ops/grafana/**` | provisioning + campagne d'alertes (`grafana-alerts.json`) | 7 panneaux, 3 règles | Conforme (voir §7) |
| REQ-S01 | `access_node.cpp` (`networkOk_`), `main.py` | UN-08, UN-13, FI-02 | OK ; coupure détectée en 0,22 s, reconnexion 0,82 s | Conforme |
| REQ-S02 | `main.require_admin` | `test_protected_api`, `test_up_auth_matrix`, `test_up_fail_closed…`, ST-02 | OK | Conforme |
| REQ-S03 | `.gitleaks.toml`, Jenkins Credentials, `set +x` | Gitleaks (pipeline), INC-02 | 0 fuite sur l'historique ; secret injecté détecté | Conforme |
| REQ-I01 | `event_json.cpp`, `store.validate_event` | UN-10, UN-11, UN-12, IT-01, IT-04 | OK | Conforme |
| REQ-C01 | `include/hal.hpp`, `backend/Dockerfile`, `node/Dockerfile` | UN-13, UN-14, construction des images, ST-01 | OK | Conforme |

Bilan : **17 conformes, 2 partiels (REQ-F05, REQ-F07), 0 non couverte.**

## 5. Injections de défauts et fiches d'incident

Les mutations INC-01, 03, 06, 07 et le secret INC-02 ont été injectés dans un **clone jetable**
(jamais dans le dépôt), puis les tests ont été rejoués. Journal brut : `inject.log`, `inc02.log`.
INC-04 et INC-05 sont de **vrais défauts** trouvés pendant la campagne.

| Fiche | Type | Défaut | Exigence | Détection (étape) | Observé | Correctif / retest | Statut |
|---|---|---|---|---|---|---|---|
| INC-01 | Fonctionnel (scénario 1, badge révoqué) | contrôle de révocation supprimé | REQ-F02/F03 | Tests C++ | UN-03 et UN-15 échouent (88 % OK) | revert → 16/16 | Détecté |
| INC-02 | Sécurité | clé d'accès en dur dans `ops/mosquitto-prod.conf` | REQ-S03 | Gitleaks | `leaks found: 1`, règle `aws-access-token`, ligne 4, code retour 1 | commit non poussé | Détecté |
| INC-03 | Régression | reverrouillage automatique à 3 s supprimé | REQ-F04 | Tests C++ | UN-05, UN-13, UN-15 échouent | revert → 16/16 | Détecté |
| INC-06 | Fonctionnel (scénario 3, porte maintenue ouverte) | seuil d'alarme 10 s → 20 s | REQ-F06 | Tests C++ | UN-07, UN-13, UN-15 échouent | revert → 16/16 | Détecté |
| INC-07 | Robustesse | contrôle de la décision désactivé dans le backend | REQ-F10 | Tests Python | 2 tests échouent | revert → 28/28 | Détecté |
| FI-02 | Panne (scénario 2, réseau/MQTT) | broker arrêté puis relancé (staging) | REQ-S01/N02 | Tests système + métrique `accessnode_mqtt_connected` + alerte Grafana | détection 0,22 s, API toujours saine, reconnexion 0,82 s, événement post-panne stocké | — | PASS |
| FI-03 | Panne | conteneur API redémarré | REQ-N02 | Tests système | santé en 1,37 s, journal conservé | — | PASS |
| **INC-04** | **Défaut réel** | même `event_id` en majuscules → 2e entrée du journal | REQ-N03 | nouveau test unitaire | test rouge sur `7bf693f` (`assert True is False`) | UUID normalisé (`store.py`) ; test vert | Corrigé |
| **INC-05** | **Défaut réel** | le nœud C++ perdait ses derniers messages MQTT à l'arrêt (déconnexion avant envoi, « Broken pipe » côté broker) | REQ-F07/I01 | test d'intégration IT-04 | 4 « sent » affichés, 0 stocké | attente du PUBACK QoS 1 (`mqtt_publisher.cpp`) ; IT-04 vert | Corrigé |

**INC-08 (défaut réel, supervision)** : l'alerte « rejets MQTT » ne se déclenchait pas après un redémarrage de l'API,
car la série Prometheus n'existait pas avant le premier rejet. Correctif : séries créées à 0 au démarrage
(`test_up_metric_series_exist_at_zero`). Retest sur staging (build #22) : *firing* 51 s après une trame invalide
(`grafana-alert-rejets-retest.log`). Statut : corrigé.

## 6. Analyse statique et sécurité

| Contrôle | Résultat local (14/12) |
|---|---|
| cppcheck 2.17 (warning, style, performance, portability) | 0 défaut (1 faux positif documenté par `cppcheck-suppress`) |
| ruff (E4, E7, E9, F, B) | 0 défaut |
| bandit (backend) | 0 problème |
| pip-audit (`requirements.txt`) | « No known vulnerabilities found » |
| Gitleaks (historique de la branche) | 0 fuite |
| Trivy image API (avant : `accessnode-api:17`) | 54 HIGH, 0 CRITICAL |
| Trivy image API durcie | 48 HIGH, 0 CRITICAL, 0 corrigeable dans Debian ; voir `docs/SECURITE.md` |
| SonarQube | en attente du build Jenkins (clé corrigée `AccessNode`) |

## 7. Supervision (REQ-N04)

Tableau de bord provisionné `ops/grafana/dashboards/accessnode-overview.json` (7 panneaux) et
3 règles d'alerte `ops/grafana/provisioning/alerting/accessnode-rules.yml`, notification par webhook
vers `ops/alert-receiver`. Campagne de déclenchement / retour à la normale : `grafana-alerts.json` ;
retest de l'alerte des rejets : `grafana-alert-rejets-retest.log`.

## 8. Écarts et limites

- **REQ-F05** : la périodicité de 200 ms relève de la boucle matérielle ; la simulation appelle
  `tick()` à chaque commande. À valider sur cible (HIL) si le banc existe.
- **REQ-F07** : la pseudonymisation du badge n'est pas implémentée (le badge est stocké en clair).
- **Cahier des charges v1.0** non retenu : LOCKOUT après 3 refus, état SAFE après 3 lectures de porte
  en erreur ou liaison perdue > 60 s, trame `{v,id,ts,seq,uid,decision}`, `/api/v1/events`.
- Les tests de performance sont exécutés sur un poste Windows / Docker Desktop (12 CPU), sans charge
  concurrente : ce sont des ordres de grandeur, pas une garantie de production.
