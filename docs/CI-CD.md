# CI/CD AccessNode — Jenkins, SonarQube, Nexus, Gitleaks, Trivy

## Objectif

Pipeline Jenkins qui :

1. compile le C++ et lance CTest ;
2. mesure la couverture C++ et Python (**seuil 80 %**) ;
3. scanne les secrets (**Gitleaks**) ;
4. scanne les vulnérabilités FS + image Docker (**Trivy**) ;
5. analyse la qualité (**SonarQube** + Quality Gate) ;
6. empaquette et publie l’artefact sur **Nexus**.

## Prérequis

- Docker Desktop (ou moteur Docker) démarré
- Dépôt GitHub : `https://github.com/FER-KHLIFI/devops`
- Plugins Jenkins : **Docker Pipeline**, **JUnit**, **SonarQube Scanner**, **Pipeline**

## 1. Démarrer la stack DevOps

Depuis la racine du projet :

```bash
docker compose -f docker-compose.devops.yml up -d
```

| Service   | URL                      | Identifiants initiaux      |
|-----------|--------------------------|----------------------------|
| Jenkins   | http://127.0.0.1:8080    | selon image / 1er démarrage |
| SonarQube | http://127.0.0.1:9001    | `admin` / `admin` (à changer) |
| Nexus     | http://127.0.0.1:8081    | `admin` + mot de passe dans le conteneur |

Mot de passe admin Nexus :

```bash
docker exec devops-nexus cat /nexus-data/admin.password
```

## 2. Préparer SonarQube

1. Se connecter → créer un projet manuel `AccessNode`.
2. Générer un token utilisateur.
3. Dans Jenkins → **Credentials** → Secret text `sonar-token`.
4. **Manage Jenkins → System → SonarQube servers** : URL `http://sonarqube:9000`, credential token.

## 3. Préparer Nexus

1. Créer un dépôt **raw (hosted)** nommé `accessnode-raw`.
2. Jenkins Credentials → Username/Password `nexus-creds` (compte Nexus).

## 4. Job Jenkins Pipeline

1. Job `accessnodes`, « Pipeline script from SCM », dépôt `https://github.com/FER-KHLIFI/devops.git`.
2. Branch Specifier : `**` pour que chaque push, sur toute branche, déclenche le pipeline (`pollSCM`, 2 min).
3. Script Path : `Jenkinsfile`.
4. Plugins : **JUnit** (rapports de tests) et **Prometheus metrics** (supervision du pipeline).

## 5. Étapes du pipeline

| Étape | Contenu | Bloquant |
|---|---|---|
| Checkout, Prepare | code, version `0.5.0-b<build>`, outils | oui |
| Tests et analyses (**en parallèle**) | C++ : build, tests, couverture de tout `src/` · Python : tests, couverture · ruff, bandit, pip-audit, cppcheck · Gitleaks | oui (pip-audit : avertissement) |
| Build Images, Trivy | images Docker, vulnérabilités, SBOM CycloneDX | CRITICAL corrigeable |
| SonarQube, Quality Gate | analyse et attente du verdict | oui |
| Package | binaire, passerelle, sources, images, SBOM, empreintes | oui |
| Deploy Staging, System Tests | intégration, système, robustesse, performance | oui |
| Traçabilité | matrice `reports/traceability.md` | oui |
| Publish Nexus | branche `main` seulement, avec vérification des empreintes | oui |

Les déploiements utilisent `ops/staging/deploy.sh` (`docker run`) car le conteneur Jenkins n'a pas le
module Compose. DAST (ZAP) et promotion manuelle, recommandés par le cahier des charges, ne sont pas en place.

## 6. Preuves pour le rapport

- Capture Jenkins (stages verts)
- Sortie couverture C++ / Python ≥ 80 %
- Rapport Gitleaks + Trivy
- Dashboard SonarQube (bugs / smells / coverage)
- Artefact listé dans Nexus `accessnode-raw`
