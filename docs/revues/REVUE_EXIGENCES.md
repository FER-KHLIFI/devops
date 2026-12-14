# Revue formelle des exigences

**Statut : PRÉPARÉE — pas encore tenue.** À remplir pendant la réunion, sans rien pré-remplir.

Document revu : `docs/validation/exigences.json` (19 exigences) et `REGISTRE_RISQUES.md`.
Base de départ : journal de revue préparé le 29/10/2026 (10 anomalies potentielles AN-01 à AN-10).

| Champ | Valeur |
|---|---|
| Date et durée | |
| Participants | |
| Modérateur / rédacteur | |

## Liste de contrôle
| Point | OK / NOK | Observation |
|---|---|---|
| Identifiant unique et priorité | | |
| Une seule action, exprimée avec « doit » | | |
| Grandeurs, unités, plages, tolérances | | |
| Comportement en erreur et hors plage | | |
| Termes ambigus définis | | |
| Absence de contradiction | | |
| Testable avec un critère d'acceptation | | |
| Qualités ISO 25010 pertinentes | | |
| Interfaces : formats, erreurs, périodes | | |
| Contraintes matérielles et réglementaires | | |

## Anomalies du 29/10 : décision du binôme
| ID | Sujet | Accepter / Rejeter | Vérifié dans le code par |
|---|---|---|---|
| AN-01 | lectures multiples d'un badge | | UN-06 |
| AN-02 | badge actif et révocation | | UN-03 |
| AN-03 | départ de la temporisation de 3 s | | UN-05 |
| AN-04 | porte refermée avant 10 s | | UN-07 |
| AN-05 | schéma du journal et pseudonymisation | | `test_up_badge_is_pseudonymized` |
| AN-06 | message MQTT corrompu | | IT-03 |
| AN-07 | conditions de mesure du p95 | | PF-01 |
| AN-08 | clé de déduplication | | IT-02 |
| AN-09 | évacuation en cas de panne | | hors périmètre logiciel |
| AN-10 | champs JSON obligatoires | | UN-10, IT-03 |

## Nouvelles anomalies trouvées en réunion
| ID | Exigence | Description | Sévérité | Décision | Responsable |
|---|---|---|---|---|---|
| | | | | | |

## Validation
| Membre | Décision (accepté / à corriger) | Date |
|---|---|---|
| Firas Khlifi | | |
| Mhennia Belhadj Ammar | | |
