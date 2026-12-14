# Registre des risques

Reprise de la version 0.1 du 29/10/2026 (binôme), complétée avec les tests réellement implémentés.
Probabilité P et impact I de 1 à 3, score = P × I. **Statut : à confirmer en revue des exigences.**

Priorité de test : 9 = revue formelle, fuzzing et partitions ; 6 = valeurs limites, table de décision,
transitions ; 4 et moins = partitions et valeurs limites.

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

## Risques projet

| ID | Risque | P | I | Score | Atténuation |
|---|---|---|---|---|---|
| R-P01 | Pas de lecteur RFID ni de serrure réels | 3 | 2 | 6 | HAL et simulateur (SIL) ; aucun résultat HIL revendiqué |
| R-P02 | Jenkins, SonarQube, Nexus trop complexes → pipeline incomplet | 2 | 3 | 6 | Pipeline construit par étapes, chaque étape vérifiée par un build |
| R-P03 | Coordination du binôme → revues en retard | 2 | 2 | 4 | Pull Requests, listes de contrôle, répartition explicite |
