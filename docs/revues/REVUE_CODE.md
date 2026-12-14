# Revue formelle du code

**Statut : PRÉPARÉE — pas encore tenue.** La preuve est la Pull Request GitHub (commentaires et approbation
du relecteur) ; ce journal en reprend le résultat.

| Champ | Valeur |
|---|---|
| Pull Request (lien) | |
| Commit revu | |
| Auteur / relecteur | |
| Date et durée | |

## Liste de contrôle
| Point | Fichiers à regarder | OK / NOK |
|---|---|---|
| Serrure verrouillée par défaut et en cas de panne | `src/access_node.cpp`, `src/access_controller.cpp` | |
| Refus des badges inconnus, révoqués, malformés | `src/access_node.cpp` | |
| Temporisations conformes (3 s, 10 s, 1 s, 200 ms) | `src/` | |
| Validation stricte des messages | `backend/store.py` | |
| Journal protégé et pseudonymisé | `backend/main.py`, `backend/store.py` | |
| Aucun secret dans le code ni les journaux | tout le dépôt | |
| Chaque comportement a un test | `tests/`, `backend/tests/` | |
| Étapes bloquantes du pipeline | `Jenkinsfile` | |

## Anomalies
| N° | Fichier:ligne | Description | Sévérité | Correction (commit) | Clos |
|---|---|---|---|---|---|
| | | | | | |

## Décision
Approuvé / à corriger : ______   Relecteur : ______   Date : ______
