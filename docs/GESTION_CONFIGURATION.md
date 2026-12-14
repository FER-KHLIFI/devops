# Gestion de configuration

## Stratégie de branches
- `main` : toujours livrable ; aucune écriture directe.
- `feature/<sujet>`, `fix/<sujet>`, `docs/<sujet>` : une branche par changement, courte.
- `defaut/<n>-<sujet>` : défauts injectés volontairement pour vérifier la chaîne ; **jamais fusionnées**.

## Fusion
1. Ouvrir une Pull Request vers `main`.
2. Le pipeline de la branche doit être vert.
3. L'**autre** membre relit avec la liste de `.github/pull_request_template.md` et approuve.
4. Fusion par « Merge commit » (l'historique des deux auteurs est conservé).

Constat honnête : les Pull Requests n° 1 à 4 ont été fusionnées sans relecture par l'autre membre.
La règle s'applique à partir de l'audit du 14/12/2026.

## Commits
Petits, fréquents, message à l'impératif expliquant le « pourquoi ». Chaque membre committe avec son compte.

## Versions
Version applicative `0.5.0-b<build>` publiée dans Nexus. Le tag `v1.0` est posé sur `main` uniquement après
validation de tous les contrôles obligatoires, puis le dépôt est gelé.

## Secrets
Aucun secret dans Git : Jenkins Credentials et fichier `.env` ignoré. Gitleaks bloque le pipeline.
