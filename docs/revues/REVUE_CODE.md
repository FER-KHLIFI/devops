# Revue formelle du code

**Statut : TENUE le 14/12/2026, Pull Request approuvée.** La preuve est la Pull Request GitHub (commentaires et approbation
du relecteur) ; ce journal en reprend le résultat.

| Champ | Valeur |
|---|---|
| Pull Request (lien) | https://github.com/FER-KHLIFI/devops/pull/6 |
| Commit revu | `5b48bbb` |
| Auteur / relecteur | FER-KHLIFI / compte GitHub `belhajmariem25-beep` |
| Date et durée | 14/12/2026 18:40 UTC ; durée non relevée |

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

## Fichiers relus et points déclarés vérifiés par le relecteur
`backend/main.py`, `backend/store.py`, `src/access_controller.cpp` : validation des entrées avant enregistrement,
serrure verrouillée en cas d'erreur, erreurs gérées et journalisées, doublons ignorés, aucun secret, code
lisible et testé. Texte complet : revue de la Pull Request sur GitHub.

## Remarque et question du relecteur
| N° | Contenu | Suite donnée |
|---|---|---|
| 1 | Documenter dans le README la normalisation de `event_id` | README complété |
| 2 | Quel test prouve que les messages ne sont pas perdus à l'arrêt du nœud (INC-05) ? | IT-04, `test_it04_cpp_node_end_to_end` |

## Décision
Approuvé. Relecteur : `belhajmariem25-beep`. Date : 14/12/2026.
