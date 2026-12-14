# Checklist finale de conformité (14/12/2026)

Base : cahier des charges EET3S1.3-TVD, 54 points du tableau `docs/AUDIT_CONFORMITE.md`.
Preuves : builds Jenkins de la branche `feature/conformite-cdc` (#25 à #32). **`main` ne contient pas encore
ces corrections.**

Légende : ✔ fait ; ◐ partiel ; ✘ manquant ; — sans objet.

| Exigence | Technique | Validation obtenue | Preuve sauvegardée | Action humaine |
|---|---|---|---|---|
| SUJ-01 à SUJ-07 | ✔ | build #25 | artefacts Jenkins | — |
| SUJ-08 (IA) | — | — | — | — |
| §2.1 exigences, critères, risques, tests | ✔ | 19/19 au build #25 | `traceability.md` | confirmer en revue |
| VAL-01 risques, VAL-02 plan de test | ✔ | revue non tenue | dépôt | approuver en revue |
| VAL-03 à VAL-06 | ✔ | tests verts | JUnit | — |
| VAL-07 couverture par composant | ✔ | C++ 98 %, Python 100 % (#25) | rapports de couverture | — |
| VAL-08 traçabilité, VAL-09 statique | ✔ | #25 | artefacts | — |
| VAL-10 deux revues formelles | ◐ formulaires prêts | ✘ | ✘ | **tenir les deux revues** |
| VAL-11 trois défauts détectés | ✔ | #26, #29, #28 puis #30 à #32 verts | `FICHES_INCIDENT.md` | — |
| GIT-01 dépôt, enseignante ajoutée | ◐ | ✘ | ✘ | **ajouter l'enseignante** |
| GIT-02 relecture par l'autre membre | ✘ | ✘ | ✘ | **Mhennia relit la Pull Request** |
| GIT-03 contribution des deux membres | ✘ | ✘ | ✘ | **commits de Mhennia** |
| GIT-04 tags et README | ◐ README fait | — | dépôt | accord pour `v1.0` |
| GIT-05 aucun secret | ✔ | Gitleaks | rapport | — |
| Déclenchement à chaque push | ◐ `main`, `feature/conformite-cdc`, `defaut/*` | builds #26 à #32 automatiques | journal | élargir la liste si besoin |
| Étapes 1 à 7, 10 à 12, parallélisme, archivage | ✔ | #25 | artefacts | — |
| Étape 9 publication Nexus (avec images) | ◐ écrite | à vérifier après fusion | version 0.5.0-b22 (ancien format) | fusionner |
| DAST, promotion manuelle (recommandés) | ✘ | — | — | facultatif |
| Métriques, Grafana, Jenkins supervisé, alertes | ✔ | métrique Jenkins lue par Prometheus | dépôt, `docs/evidence/` | captures |
| Portes qualité (tests, couverture, secrets, images) | ✔ | #25, #26 à #29 | artefacts | — |
| SonarQube : hotspots revus | ◐ | Quality Gate OK | — | **vérifier l'onglet Security Hotspots** |
| Fiche de proposition (annexe A) | ✘ | ✘ | ✘ | **la retrouver ou la rédiger** |
| Rapport PDF structuré (§5.3) | ◐ | — | `RAPPORT_FINAL.pdf` | captures, répartition du travail |
| Diapositives (PDF ou PPTX), 5 min | ◐ | — | — | exporter après mise à jour |
| Démonstration 10 min, deux membres | ◐ guide prêt | ✘ | — | répéter |
| IA et outils déclarés | ✔ | — | rapport §10.2 | relire |
| Chaque membre explique tout | ✘ | ✘ | — | répétition à deux |

Estimation : **39 points validés, 10 partiels, 5 manquants sur 54** (72 %, ou 81 % avec les partiels à
moitié). Le projet n'est pas terminé.
