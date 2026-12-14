# Captures d'écran à réaliser (par le binôme)

Ranger les fichiers dans `docs/evidence/captures/` avec ces noms. Vérifier qu'aucun jeton ni mot de passe
n'est visible. Le numéro du build doit apparaître sur les captures Jenkins.

| N° | Fichier | Contenu | Adresse |
|---|---|---|---|
| 1 | `01-jenkins-build-35.png` (fait) | dernier build vert de `main` | http://localhost:8080/job/accessnodes/ |
| 2 | `02-jenkins-tests.png` | page « Résultats des tests » du même build | build → Test Result |
| 3 | `03-jenkins-defauts-rouges.png` (fait) | builds rouges #26 à #29 dans l'historique | page du job |
| 4 | `04-jenkins-artefacts.png` | artefacts archivés (couverture, traçabilité) | build → Artefacts |
| 5 | `05-sonar-gate.png` (fait) | projet `AccessNode`, Quality Gate | http://localhost:9001 |
| 6 | `06-sonar-hotspots.png` | onglet Security Hotspots | http://localhost:9001 |
| 7 | `07-nexus.png` (fait) | `accessnode-raw`, version publiée | http://localhost:8081 |
| 8 | `08-grafana.png` (fait, avec les panneaux Jenkins) | panneaux 1 à 7 | http://localhost:3003 |
| 9 | `09-grafana-jenkins.png` | panneaux Jenkins | http://localhost:3003 |
| 10 | `10-grafana-alertes.png` (fait) | les règles d'alerte | http://localhost:3003 → Alerting |
| 11 | `11-dashboard.png` | tableau de bord, badges pseudonymisés | http://localhost:8002/dashboard |
| 12 | `12-pr-revue.png` (fait) | Pull Request avec la relecture de Mhennia | GitHub |
