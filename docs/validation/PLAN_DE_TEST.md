# Plan de test PT-ACCESSNODE-001 (structure ISO/IEC/IEEE 29119-3)

Version 1.0 — 14/12/2026. Remplace le brouillon 0.1 du 29/10/2026. Auteurs : Firas Khlifi, Mhennia Belhadj Ammar.
**Statut : à approuver en revue des exigences.**

## 1. Objet et périmètre
Objet : nœud C++ à HAL simulée, communication MQTT JSON v1, passerelle FastAPI, journal SQLite, supervision.

Testé : autorisation et refus des badges, gâche, porte et alarme, perte de communication, validation des
messages, journal, contrôle d'accès, métriques, performance, reprise, chaîne CI/CD.

Non testé : matériel réel (HIL), résistance physique, clonage RFID, disponibilité 24/7.

## 2. Niveaux, types et environnements
| Niveau | Contenu | Outil | Environnement | Déclenchement |
|---|---|---|---|---|
| Unitaire embarqué | UN-01 à UN-17, SIM-01 à SIM-03 | CTest, gcovr | conteneur `accessnode-cpp-ci` | chaque build |
| Unitaire applicatif | `backend/tests` | pytest, pytest-cov | Jenkins | chaque build |
| Intégration | IT-01 à IT-04 (nœud → broker → API → base) | pytest | staging Docker | après déploiement |
| Système / smoke | ST-01, ST-02 | pytest, httpx | staging Docker | après déploiement |
| Robustesse | FI-02 (broker coupé), FI-03 (API redémarrée) | pytest, docker | staging Docker | après déploiement |
| Performance | PF-01 à PF-03, UN-16 | pytest | staging Docker | après déploiement |
| Statique et sécurité | cppcheck, ruff, bandit, pip-audit, SonarQube, Gitleaks, Trivy | — | Jenkins | chaque build |
| Acceptation | scénario de démonstration | manuel | staging | avant v1.0 |

## 3. Techniques de conception
Partitions d'équivalence, valeurs limites, table de décision, transitions d'états, estimation d'erreur.
Exemples commentés dans `DOSSIER_VALIDATION.md` §3. La profondeur suit le score de risque
(`REGISTRE_RISQUES.md`).

## 4. Doublures et données
HAL simulée (lecteur, porte, gâche, alarme, liaison), horloge simulée, faux client MQTT, base temporaire.
Badges fictifs `RFID-001` à `RFID-003`. Aucune donnée personnelle réelle.

## 5. Critères
- **Entrée** : compilation réussie, environnement de staging sain.
- **Sortie** : 100 % des tests réussis ; couverture de lignes ≥ 80 % par composant ; 0 bug et 0
  vulnérabilité nouveaux, hotspots revus ; 0 secret ; 0 vulnérabilité critique corrigeable ; toute exigence
  CONFORME dans la matrice générée.
- **Acceptation** : critères de chaque exigence (`exigences.json`) satisfaits.
- **Suspension** : environnement de staging indisponible ou échec d'une étape bloquante.

## 6. Livrables de test
Rapports JUnit, couverture, `traceability.md`, rapports d'analyse, archivés par build Jenkins ; fiches d'incident.

## 7. Rôles
Développement et tests répartis entre les deux membres ; le code testé est relu par l'autre membre via Pull Request.
