# Revue formelle des exigences

**Statut : TENUE** (compte rendu déposé par Mhennia, commit `dc84ebe`). NA-01 et NA-02 corrigées dans la Pull Request de clôture.

Document revu : `docs/validation/exigences.json` (19 exigences) et `REGISTRE_RISQUES.md`.
Base de départ : journal de revue préparé le 29/10/2026 (10 anomalies potentielles AN-01 à AN-10).

| Champ | Valeur |
|---|---|
| Date et durée |16/12/2025, 45 min |
| Participants |Firas khlifi, Mhennia Belhadj Ammar|
| Modérateur / rédacteur |Mhennia (modératrice, rédactrice) ; Firas (auteur des exigences)

## Liste de contrôle
| Point | OK / NOK | Observation |
|---|---|---|
| Identifiant unique et priorité |OK|19 ID uniques, 13 en P1, 6 en P2, risque associé à chacune|
| Une seule action, exprimée avec « doit » |NOK|énoncés sans « doit » ; F06, F08 et C01 combinent deux actions|
| Grandeurs, unités, plages, tolérances |OK|unités et plages partout, tolérance explicite pour F04 (3,0 ± 0,2 s)|
| Comportement en erreur et hors plage |OK|défini pour badge, message, réseau et jeton (reste l'erreur capteur de porte, voir NA-04)|
| Termes ambigus définis |OK|précisés par AN-01, AN-02, AN-05 et le code|
| Absence de contradiction |OK|aucune contradiction interne ; écart avec le cahier des charges v1.0 à faire valider par l'encadrante|
| Testable avec un critère d'acceptation |OK|19 exigences sur 19 ont un critère et des tests, matrice générée automatiquement|
| Qualités ISO 25010 pertinentes |OK|performance, fiabilité, sécurité, maintenabilité et portabilité couvertes ; utilisabilité non pertinente pour un prototype|
| Interfaces : formats, erreurs, périodes |OK|MQTT et HTTP définis, avec les erreurs ; ajouter version au critère REQ-I01 (NA-02)|
| Contraintes matérielles et réglementaires |OK|HAL simulée sans matériel réel, pseudonymisation RGPD, évacuation hors périmètre logiciel|

## Anomalies du 29/10 : décision du binôme
| ID | Sujet | Accepter / Rejeter | Vérifié dans le code par |
|---|---|---|---|
| AN-01 | lectures multiples d'un badge |Accepter | UN-06 |
| AN-02 | badge actif et révocation |Accepter | UN-03 |
| AN-03 | départ de la temporisation de 3 s |Accepter | UN-05 |
| AN-04 | porte refermée avant 10 s |Accepter | UN-07 |
| AN-05 | schéma du journal et pseudonymisation |Accepter | `test_up_badge_is_pseudonymized` |
| AN-06 | message MQTT corrompu |Accepter | IT-03 |
| AN-07 | conditions de mesure du p95 |Accepter | PF-01 |
| AN-08 | clé de déduplication |Accepter | IT-02 |
| AN-09 | évacuation en cas de panne |Accepter | hors périmètre logiciel |
| AN-10 | champs JSON obligatoires |Accepter | UN-10, IT-03 |

## Nouvelles anomalies trouvées en réunion
| ID | Exigence | Description | Sévérité | Décision | Responsable |
|---|---|---|---|---|---|
NA-01 | REQ-F07 | §8 du dossier de validation dit encore que la pseudonymisation n'est pas faite, alors que le code la fait | Mineure | À corriger | Firas
NA-02 | REQ-I01 | Le critère oublie le champ version | Mineure | À corriger | Firas
NA-03 | Toutes | Énoncés sans « doit », F06, F08 et C01 combinent deux actions | Mineure | Accepté pour v1.0, reformulation notée | Firas
NA-04 | REQ-F05/F06 | Aucune exigence si le capteur de porte est en erreur | Moyenne | Limite acceptée et écrite | Firas


## Validation
| Membre | Décision (accepté / à corriger) | Date |
|---|---|---|
| Firas Khlifi |Accepté sous réserve des corrections NA-01 et NA-02|01/01|
| Mhennia Belhadj Ammar |Accepté sous réserve des corrections NA-01 et NA-02|01/01|
