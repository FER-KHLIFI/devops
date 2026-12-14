# Fiches d'incident — défauts injectés et détectés par la chaîne (VAL-11)

Campagne du 14/12/2026, job Jenkins `accessnodes`. Chaque défaut a été poussé sur une branche `defaut/*`
(jamais fusionnée) ; Jenkins l'a construit et a refusé la livraison. Les heures sont en UTC.

## FI-J01 — Badge révoqué accepté (défaut fonctionnel)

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

## FI-J02 — Empreinte cryptographique faible (défaut de sécurité)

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

## FI-J03 — Porte non reverrouillée (régression)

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

## Défauts réels trouvés pendant le projet

Décrits dans `DOSSIER_VALIDATION.md` §5 : doublon par UUID en majuscules, messages MQTT perdus à l'arrêt
du nœud, alerte Grafana qui ne pouvait pas se déclencher.
