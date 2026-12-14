# Checklist de conformité au cahier des charges du module

État au 14/12. « Conforme » signifie qu'une preuve existe. Les preuves P.. renvoient à `INVENTAIRE_PREUVES.md`.

| Exigence du module | Preuve | État |
|---|---|---|
| Système cyberphysique : ≥ 2 capteurs, 1 actionneur (simulés) | `include/hal.hpp` : lecteur, capteur de porte, liaison ; gâche et alarme | Conforme |
| Matériel simulé isolé | HAL, `src/main.cpp`, tests UN-13/14 | Conforme |
| ≥ 12 exigences vérifiables | 19 exigences, `DOSSIER_VALIDATION.md` §1 | Conforme |
| Traçabilité exigences, code, tests, résultats | `DOSSIER_VALIDATION.md` §4 | Conforme (17), partiel (F05, F07) |
| ≥ 4 techniques ISTQB | `DOSSIER_VALIDATION.md` §3 | Conforme |
| Tests unitaires, intégration, système automatisés | CTest, pytest, `tests/system` (P01) | Conforme |
| Couverture ≥ 80 % par composant | seuils bloquants dans le `Jenkinsfile` ; C++ 98 %, Python 100 % (P07) | Conforme |
| Revues de code formelles | modèle de PR avec checklist | **Non démontré** (P12) |
| Branches et Pull Requests | PR 1, 2 et 3 fusionnées (`acc8cc1`, `2715142`, `3e3a92b`) | Conforme |
| Pipeline Jenkins déclaratif | `Jenkinsfile` | Conforme |
| Intégration continue automatique | builds #20 et #21 déclenchés par `pollSCM` après fusion | Conforme |
| Rapports JUnit | XML produits et archivés ; plugin JUnit absent dans Jenkins | Partiel (installer le plugin JUnit) |
| Analyse statique et Quality Gate | ruff, bandit, cppcheck ; Quality Gate OK aux builds #21 et #22 (P08) | Conforme |
| Dépendances et sécurité, Gitleaks, Trivy | P07, `SECURITE.md` | Conforme |
| Publication dans Nexus | build #22 : 6 fichiers publiés et vérifiés par SHA-256 (P09) | Conforme |
| Staging et smoke tests | `ops/staging/deploy.sh`, ST-01/02 (P01) | Conforme (étapes Jenkins des builds #21 et #22) |
| Supervision ≥ 4 panneaux, ≥ 2 alertes | 7 panneaux, 3 règles ; 2 déclenchées (P06) | Conforme ; 3e alerte à retester (P10) |
| Surveillance du système et du pipeline | métriques Prometheus de la passerelle ; pipeline suivi dans Jenkins | Partiel (pas de métriques Jenkins dans Grafana) |
| Trois injections de défauts documentées | 5 injections (P04, P05) | Conforme |
| Analyse des risques | `RAPPORT_FINAL.md` §4.2 | Conforme |
| Dossier de validation | `docs/validation/DOSSIER_VALIDATION.md` | Conforme |
| Rapport ≤ 30 pages | `docs/rapport/RAPPORT_FINAL.pdf`, 21 pages | Conforme |
| Présentation et démonstration | diapositives, `SCRIPT_ORAL.md`, `GUIDE_DEMO.md` | Prêt, répétition à faire |
