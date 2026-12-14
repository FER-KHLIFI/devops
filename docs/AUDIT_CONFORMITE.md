# Audit de conformité au cahier des charges EET3S1.3-TVD (2026–2027)

> Ce tableau décrit l'état **avant corrections** (build #23). L'état après corrections est dans
> `docs/soutenance/CHECKLIST_CONFORMITE.md`.

Référence : cahier des charges officiel ESPRIM, 10 pages. État constaté le 14/12/2026 sur `main` (`a92bedb`),
build Jenkins **#23** (SUCCESS). « VALIDÉ » signifie qu'une preuve d'exécution existe.
Niveau : O = obligatoire, R = recommandé, Opt = optionnel.

Les preuves de build sont dans Jenkins (job `accessnodes`), les preuves de campagne dans
`docs/evidence/2026-12-14/`.

## Sujet (§2)

| ID | Exigence | N. | Fichier / fonction | Test automatisé | Résultat mesuré | Build / commit | Preuve | Statut | Action |
|---|---|---|---|---|---|---|---|---|---|
| SUJ-01 | ≥ 2 capteurs, ≥ 1 actionneur | O | `include/hal.hpp` : lecteur RFID, contact de porte ; gâche, alarme | UN-13, UN-14 | 16/16 | #23 | rapport CTest | VALIDÉ | — |
| SUJ-02 | Logique séparée du matériel, testable sur PC | O | HAL + `AccessController` | UN-13, UN-14 | 16/16 | #23 | CTest | VALIDÉ | — |
| SUJ-03 | Communication avec format défini | O | MQTT, JSON v1 (`event_json.cpp`) | UN-10 à UN-12, IT-04 | 11/11 système | #23 | `system-results.xml` | VALIDÉ | — |
| SUJ-04 | Composant applicatif en conteneur | O | `backend/Dockerfile` | ST-01 | staging sain | #23 | log du build | VALIDÉ | — |
| SUJ-05 | Sûreté et sécurité | O | verrouillage sur panne ; jeton admin, validation | UN-08, `test_up_auth_matrix` | verts | #23 | rapports | VALIDÉ | — |
| SUJ-06 | Contrainte non fonctionnelle mesurable | O | p95 décision < 500 ms | PF-01, PF-03 | p95 API 3,99 ms ; bout en bout 14,33 ms | campagne 14/12 | `perf-report.json` | VALIDÉ | — |
| SUJ-07 | Simulateur produisant des données et injectant des défauts | O | `accessnode` (porte en erreur, réseau coupé), bancs pytest | UN-14, IT-03, FI-02 | verts | #23 | rapports | VALIDÉ | ajouter un scénario de démonstration rejouable |
| SUJ-08 | Composant IA | Opt | — | — | — | — | — | Sans objet (pas d'IA, MLOps non requis) | — |
| §2.1 | ≥ 12 exigences (≥ 6 F, ≥ 3 NF, ≥ 2 S), identifiant, critère, risque, test | O | 19 exigences, `DOSSIER_VALIDATION.md` | matrice §4 | 17 conformes, 2 partielles (F05, F07) | #23 | dossier | PARTIEL | tester la période de lecture (F05), pseudonymiser le badge (F07), ajouter critère et niveau de risque |

## Validation (§3)

| ID | Exigence | N. | Élément | Résultat / preuve | Statut | Action |
|---|---|---|---|---|---|---|
| VAL-01 | Analyse des risques P × I priorisant les tests | O | registre Word (hors dépôt), rapport §4.2 | 9 risques cotés | PARTIEL | verser le registre dans le dépôt |
| VAL-02 | Plan de test type 29119-3 | O | plan Word v0.1 « brouillon », hors dépôt | non versionné, non à jour | PARTIEL | rédiger `docs/validation/PLAN_DE_TEST.md` |
| VAL-03 | ≥ 4 techniques ISTQB | O | dossier §3 : partitions, limites, table de décision, transitions, estimation d'erreur | tests verts, build #23 | VALIDÉ | — |
| VAL-04 | Unitaire, intégration, système | O | CTest (16), pytest (29), système (11) | 100 %, #23 | VALIDÉ | — |
| VAL-05 | Doublures de test | O | HAL simulée, horloge simulée, faux client MQTT | tests verts | VALIDÉ | — |
| VAL-06 | Robustesse | O | 11 trames invalides, capteur en erreur, broker coupé | verts | VALIDÉ | — |
| VAL-07 | Couverture ≥ 80 % **par composant** | O | gcovr 98 % sur 3 fichiers ; Python 100 % | `main.cpp` et `mqtt_publisher.cpp` (170 lignes) **non mesurés** ; `receiver.py` non mesuré | PARTIEL | mesurer tout le code de chaque composant dans le pipeline |
| VAL-08 | Matrice de traçabilité, de préférence automatique | O | matrice manuelle §4 | à jour au 14/12 | VALIDÉ (manuelle) | la générer à chaque build |
| VAL-09 | Analyse statique de chaque composant | O | cppcheck, ruff, bandit, SonarQube | 0 défaut bloquant, #23 | VALIDÉ | — |
| VAL-10 | 2 revues formelles (exigences, code) avec checklist et journal | O | journal de revue du 29/10 : « préparée, validation en attente » ; aucune revue de code | pas de revue tenue et signée | **MANQUANT** | tenir la revue des exigences et la revue de code |
| VAL-11 | 3 défauts détectés **par la chaîne**, avec fiche d'incident | O | INC-01, 02, 03, 06, 07 injectés dans un clone local | détectés par les outils, **pas par Jenkins** ; fiches sans numéro de build | PARTIEL | rejouer 3 défauts sur des branches, dans Jenkins |

## Gestion de configuration (§4.1)

| ID | Exigence | N. | Constat | Statut | Action |
|---|---|---|---|---|---|
| GIT-01 | Dépôt unique, enseignants ajoutés | O | dépôt public `FER-KHLIFI/devops` ; ajout de l'enseignante non vérifiable par moi | PARTIEL | ajouter Mme Ben Ismail comme collaboratrice |
| GIT-02 | Stratégie de branches documentée, fusion relue par un autre membre | O | PR 1 à 4 fusionnées **sans relecture** | **MANQUANT** (relecture) | documenter la stratégie ; relecture par Mhennia |
| GIT-03 | Contribution de chaque membre visible | O | tous les commits sont sous FER-KHLIFI | **MANQUANT** | Mhennia doit committer son propre travail |
| GIT-04 | Tags et README de reconstruction | O | aucun tag ; README périmé | **MANQUANT** | réécrire le README ; tag `v1.0` après validation |
| GIT-05 | Aucun secret dans le dépôt | O | Gitleaks : 0 fuite, #23 | VALIDÉ | — |

## Pipeline Jenkins (§4.2)

| Étape | N. | Constat (build #23) | Statut | Action |
|---|---|---|---|---|
| Jenkinsfile déclaratif, déclenché à chaque push | O | `pollSCM` ; builds #20, #21, #23 automatiques, **branche `main` seulement** | PARTIEL | surveiller aussi les autres branches |
| 1. Code et version | O | `0.5.0-b23` | VALIDÉ | — |
| 2. Compilation de chaque composant | O | CMake, images Docker | VALIDÉ | — |
| 3. Tests et rapports JUnit | O | XML produits et archivés ; **plugin JUnit absent** | PARTIEL | installer le plugin JUnit |
| 4. Couverture bloquante | O | seuil 80 % | PARTIEL (voir VAL-07) | élargir la mesure |
| 5. Analyse statique + Quality Gate bloquante | O | gate OK (`new_violations` = 0), script sort en erreur sinon | VALIDÉ ; blocage non démontré | le montrer avec un défaut ; revoir les hotspots dans SonarQube |
| 6. Gitleaks | O | 0 fuite | VALIDÉ | — |
| 7. SAST et SCA | O | bandit, pip-audit, SonarQube | VALIDÉ | — |
| 8. MLOps | si IA | — | Sans objet | — |
| 9. Publication versionnée dans Nexus | O | `0.5.0-b22` publiée et vérifiée, **manuellement activée** ; image Docker non publiée | PARTIEL | publier à chaque build de `main`, avec l'image |
| 10. Image Docker + Trivy | O | 0 CRITICAL, gate bloquante | VALIDÉ | — |
| 11. Staging automatique | O | `ops/staging/deploy.sh` (`docker run` ; compose est l'outil suggéré) | VALIDÉ | justifier le choix |
| 12. Tests système / smoke | O | 11/11 | VALIDÉ | — |
| 13. DAST (ZAP) | R | absent | MANQUANT | à ajouter si le temps le permet |
| 14. Promotion manuelle | R | absent | MANQUANT | idem |
| Parallélisation | O (§4.2) | aucune | **MANQUANT** | paralléliser tests et analyses |
| Archivage des rapports et artefacts | O | `archiveArtifacts` | VALIDÉ | — |

## Supervision et portes qualité (§4.4, §4.5)

| Exigence | N. | Constat | Statut | Action |
|---|---|---|---|---|
| Métriques applicatives collectées par Prometheus | O | `/metrics`, Prometheus de staging | VALIDÉ | — |
| Grafana ≥ 4 panneaux | O | 7 panneaux | VALIDÉ (capture à faire) | — |
| Supervision de Jenkins « comme en atelier » | O | **aucune** | **MANQUANT** | plugin Prometheus + panneau Grafana |
| ≥ 2 alertes | O | 3 alertes déclenchées | VALIDÉ | — |
| Tests 100 % bloquants | O | `ctest`, `pytest` | VALIDÉ | — |
| Couverture ≥ 80 % bloquante | O | voir VAL-07 | PARTIEL | — |
| Quality Gate : 0 bug, 0 vulnérabilité, hotspots revus | O | 0 nouvelle violation ; hotspots non vérifiés | PARTIEL | vérifier l'onglet Security Hotspots |
| 0 secret ; 0 critique corrigeable ; dépendances justifiées | O | oui | VALIDÉ | — |

## Livrables et soutenance (§5, §6)

| Exigence | N. | Constat | Statut | Action |
|---|---|---|---|---|
| Fiche de proposition (annexe A, 2 pages) | O | non trouvée dans le dépôt | **MANQUANT** (à confirmer) | retrouver la fiche remise ou la rédiger |
| Dépôt : code, tests, Jenkinsfile, Dockerfile, compose, simulateur, README, tag v1.0 | O | tout sauf README à jour et tag | PARTIEL | voir GIT-04 |
| Rapport PDF ≤ 30 pages, structure §5.3 | O | 21 pages, structure différente ; ni répartition du travail ni déclaration IA complète ; captures absentes | PARTIEL | restructurer |
| Diapositives PDF ou PPTX | O | 15 diapositives en ligne | PARTIEL | exporter ; tenir en 5 minutes |
| Démonstration en direct (commit, défaut du jury) | O | scénario de 6 minutes sans défaut en direct | PARTIEL | scénario de 10 minutes, branches surveillées |
| 5 min présentation, 10 min démo, 5 min questions, les deux membres | O | script de 15 minutes non réparti | PARTIEL | réécrire et répéter |
| Outils d'assistance et IA déclarés (§6.3) | O | non déclarés | **MANQUANT** | ajouter la déclaration |
| Chaque membre explique tout | O | répétition non faite | MANQUANT | répétition à deux |
