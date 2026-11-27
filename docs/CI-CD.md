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
| SonarQube | http://127.0.0.1:9000    | `admin` / `admin` (à changer) |
| Nexus     | http://127.0.0.1:8081    | `admin` + mot de passe dans le conteneur |

Mot de passe admin Nexus :

```bash
docker exec devops-nexus cat /nexus-data/admin.password
```

## 2. Préparer SonarQube

1. Se connecter → créer un projet manuel `accessnode`.
2. Générer un token utilisateur.
3. Dans Jenkins → **Credentials** → Secret text `sonar-token`.
4. **Manage Jenkins → System → SonarQube servers** : URL `http://sonarqube:9000`, credential token.

## 3. Préparer Nexus

1. Créer un dépôt **raw (hosted)** nommé `accessnode-raw`.
2. Jenkins Credentials → Username/Password `nexus-creds` (compte Nexus).

## 4. Job Jenkins Pipeline

1. New Item → **Pipeline** → nom `accessnode`.
2. Pipeline from SCM → Git → `https://github.com/FER-KHLIFI/devops.git` → branche `main`.
3. Script Path : `Jenkinsfile`.
4. Build with Parameters : laisser Sonar/Nexus activés après configuration ; sinon décocher pour un premier run.

## 5. Couverture en local (sans Jenkins)

```bash
# Python >= 80 %
cd backend
python -m pip install -r requirements.txt
ACCESSNODE_MQTT_ENABLED=0 python -m pytest -q tests \
  --cov=. --cov-config=../.coveragerc \
  --cov-report=term-missing --cov-fail-under=80

# C++ (WSL/Linux) >= 80 %
cmake -S . -B build-ci -DCMAKE_BUILD_TYPE=Debug -DACCESSNODE_COVERAGE=ON
cmake --build build-ci
ctest --test-dir build-ci --output-on-failure
gcovr -r . build-ci --filter='src/access_node.cpp' --fail-under-line 80
```

## 6. Preuves pour le rapport

- Capture Jenkins (stages verts)
- Sortie couverture C++ / Python ≥ 80 %
- Rapport Gitleaks + Trivy
- Dashboard SonarQube (bugs / smells / coverage)
- Artefact listé dans Nexus `accessnode-raw`
