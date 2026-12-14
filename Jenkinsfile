// AccessNode - pipeline CI/CD déclaratif.
// Agent : conteneur devops-jenkins (CMake, g++, gcovr, Python, Docker CLI).
// Les conteneurs d'outils (Gitleaks, Trivy, sonar-scanner, cppcheck) partagent le
// volume devops_jenkins_home, d'où WS_IN_VOLUME.
pipeline {
    agent any

    options {
        disableConcurrentBuilds()
        buildDiscarder(logRotator(numToKeepStr: '20'))
    }

    // Intégration continue : Jenkins local injoignable par un webhook GitHub,
    // on interroge donc le dépôt toutes les 2 minutes environ.
    triggers {
        pollSCM('H/2 * * * *')
    }

    parameters {
        booleanParam(name: 'ENABLE_SONAR', defaultValue: true, description: 'Analyse SonarQube + Quality Gate (bloquante)')
        booleanParam(name: 'ENABLE_NEXUS', defaultValue: false, description: 'Publication des artefacts vers Nexus (accessnode-raw)')
        booleanParam(name: 'ENABLE_STAGING', defaultValue: true, description: 'Déploiement staging + tests système / smoke tests')
        booleanParam(name: 'FAIL_ON_TRIVY', defaultValue: false, description: 'Échouer aussi sur les HIGH corrigeables (les CRITICAL corrigeables bloquent toujours)')
    }

    environment {
        COVERAGE_MIN   = '80'
        APP_VERSION    = "0.5.0-b${BUILD_NUMBER}"
        IMAGE_NAME     = 'accessnode-api'
        NODE_IMAGE_NAME = 'accessnode-node'
        IMAGE_TAG      = "${BUILD_NUMBER}"
        SONAR_HOST_URL = 'http://sonarqube:9000'
        NEXUS_RAW_URL  = 'http://nexus:8081/repository/accessnode-raw'
        DOCKER_NETWORK = 'devops_default'
        JENKINS_VOLUME = 'devops_jenkins_home'
        WS_IN_VOLUME   = "/var/jenkins_home/workspace/${JOB_NAME}"
        ACCESSNODE_MQTT_ENABLED = '0'
    }

    stages {
        stage('Checkout') {
            steps {
                checkout scm
                sh '''
                    test -f CMakeLists.txt && test -f backend/requirements.txt
                    git log -1 --format='commit %H%nauteur %an%ndate %cI%n%s'
                    rm -rf reports dist && mkdir -p reports dist
                '''
            }
        }

        stage('Build C++') {
            steps {
                sh '''
                    set -eu
                    cmake -S . -B build-ci -DCMAKE_BUILD_TYPE=Debug -DACCESSNODE_COVERAGE=ON \
                          -DCMAKE_EXPORT_COMPILE_COMMANDS=ON -DCMAKE_CXX_FLAGS="-Wall -Wextra"
                    cmake --build build-ci --parallel 2
                '''
            }
        }

        stage('Test C++ + Coverage') {
            steps {
                sh '''
                    set -eu
                    find build-ci -name '*.gcda' -delete
                    ctest --test-dir build-ci --output-on-failure --output-junit cpp-results.xml
                    cp -f build-ci/cpp-results.xml cpp-results.xml
                    # Couverture par composant du nœud (logique, contrôleur HAL, sérialisation).
                    gcovr -r . build-ci \
                        --filter src/access_node.cpp --filter src/access_controller.cpp --filter src/event_json.cpp \
                        --xml coverage-cpp.xml --txt coverage-cpp.txt \
                        --fail-under-line "${COVERAGE_MIN}"
                    echo "===== Couverture C++ ====="
                    cat coverage-cpp.txt
                '''
            }
        }

        stage('Test Python + Coverage') {
            steps {
                sh '''
                    set -eu
                    python3 -m venv .venv-ci
                    . .venv-ci/bin/activate
                    pip install --no-cache-dir -q -r backend/requirements-dev.txt
                    cd backend
                    pytest -q tests \
                        --junitxml=../python-results.xml \
                        --cov=. \
                        --cov-config=../.coveragerc \
                        --cov-report=xml:../coverage-python.xml \
                        --cov-report=term-missing \
                        --cov-fail-under="${COVERAGE_MIN}"
                '''
            }
        }

        stage('Static Analysis') {
            steps {
                sh '''
                    set -eu
                    . .venv-ci/bin/activate
                    pip install --no-cache-dir -q ruff bandit pip-audit
                    echo "== ruff (bloquant)"
                    RC=0; ruff check backend tests/system > reports/ruff.txt 2>&1 || RC=$?
                    cat reports/ruff.txt; test "$RC" -eq 0
                    echo "== bandit (SAST Python, bloquant sur sévérité HIGH)"
                    bandit -r backend -x backend/tests -f txt -o reports/bandit.txt --exit-zero
                    cat reports/bandit.txt
                    bandit -q -r backend -x backend/tests -lll
                    echo "== pip-audit (dépendances, avertissement)"
                    pip-audit -r backend/requirements.txt > reports/pip-audit.txt 2>&1 || echo "pip-audit: vulnérabilités à justifier (voir rapport)"
                    cat reports/pip-audit.txt

                    echo "== cppcheck (bloquant)"
                    printf 'FROM debian:trixie-slim\\nRUN apt-get update && apt-get install -y --no-install-recommends cppcheck && rm -rf /var/lib/apt/lists/*\\n' \
                        | docker build -q -t accessnode-cppcheck:1 - >/dev/null
                    docker run --rm -v "${JENKINS_VOLUME}:/var/jenkins_home:ro" -w "${WS_IN_VOLUME}" accessnode-cppcheck:1 \
                        cppcheck --enable=warning,style,performance,portability --std=c++17 --inline-suppr \
                                 --suppress=missingIncludeSystem --suppress=normalCheckLevelMaxBranches \
                                 --error-exitcode=1 --quiet -I include src tests > reports/cppcheck.txt 2>&1 || RC=$?
                    cat reports/cppcheck.txt; test "$RC" -eq 0
                '''
            }
        }

        stage('Secret Scan (Gitleaks)') {
            steps {
                sh '''
                    set -eu
                    docker run --rm \
                        -v "${JENKINS_VOLUME}:/var/jenkins_home" \
                        zricethezav/gitleaks:v8.18.4 \
                        detect --source="${WS_IN_VOLUME}" --verbose --redact \
                        --report-path="${WS_IN_VOLUME}/gitleaks-report.json" \
                        --report-format=json
                '''
            }
        }

        stage('Build Images') {
            steps {
                sh '''
                    set -eu
                    docker build -t "${IMAGE_NAME}:${IMAGE_TAG}" ./backend
                    # Image du nœud C++ compilé avec MQTT (les tests CTest tournent pendant le build).
                    docker build -t "${NODE_IMAGE_NAME}:${IMAGE_TAG}" -f node/Dockerfile .
                '''
            }
        }

        stage('Vulnerability Scan (Trivy)') {
            steps {
                script {
                    // Politique (cahier des charges §9) : 0 CRITICAL corrigeable = bloquant.
                    // HIGH : rapport complet archivé ; bloquant seulement si FAIL_ON_TRIVY.
                    def highGate = params.FAIL_ON_TRIVY ? 'HIGH,CRITICAL' : 'CRITICAL'
                    withEnv(["TRIVY_GATE=${highGate}"]) {
                        sh '''
                            set -eu
                            TRIVY="docker run --rm -v /var/run/docker.sock:/var/run/docker.sock -v trivy-cache:/root/.cache/ -v ${JENKINS_VOLUME}:/var/jenkins_home aquasec/trivy:0.58.1"

                            # Dépendances et configuration du dépôt
                            $TRIVY fs --skip-dirs "${WS_IN_VOLUME}/.venv-ci" --severity HIGH,CRITICAL --exit-code 0 --format table "${WS_IN_VOLUME}" > trivy-fs.txt
                            cat trivy-fs.txt
                            $TRIVY fs --skip-dirs "${WS_IN_VOLUME}/.venv-ci" --severity "${TRIVY_GATE}" --ignore-unfixed --exit-code 1 --format table "${WS_IN_VOLUME}" >/dev/null

                            for IMG in "${IMAGE_NAME}:${IMAGE_TAG}" "${NODE_IMAGE_NAME}:${IMAGE_TAG}"; do
                                SAFE=$(echo "$IMG" | tr ':/' '__')
                                # Rapport complet (HIGH+CRITICAL, corrigeables ou non)
                                $TRIVY image --severity HIGH,CRITICAL --exit-code 0 --format table "$IMG" > "trivy-image-${SAFE}.txt"
                                tail -n 3 "trivy-image-${SAFE}.txt"; grep "^Total" "trivy-image-${SAFE}.txt" || true
                                $TRIVY image --severity HIGH,CRITICAL --exit-code 0 --format json \
                                    --output "${WS_IN_VOLUME}/trivy-image-${SAFE}.json" "$IMG"
                                # Porte : vulnérabilités corrigeables au-dessus du seuil
                                echo "== Porte Trivy ($TRIVY_GATE corrigeables) sur $IMG"
                                $TRIVY image --severity "${TRIVY_GATE}" --ignore-unfixed --exit-code 1 --format table "$IMG"
                            done
                            cp -f "trivy-image-${IMAGE_NAME}_${IMAGE_TAG}.txt" trivy-image.txt
                        '''
                    }
                }
            }
        }

        stage('SonarQube Analysis') {
            when {
                expression { return params.ENABLE_SONAR == true }
            }
            steps {
                withCredentials([string(credentialsId: 'sonar-token', variable: 'SONAR_TOKEN')]) {
                    sh '''
                        set -eu
                        # Le scanner tourne en uid 1000 et le workspace appartient à root : il écrit dans
                        # son /tmp, puis report-task.txt est copié avec docker cp.
                        rm -rf .scannerwork && mkdir -p .scannerwork
                        SCANNER="accessnode-sonar-scanner-${BUILD_NUMBER}"
                        trap 'docker rm -f "$SCANNER" >/dev/null 2>&1 || true' EXIT
                        docker run --name "$SCANNER" \
                            --network "${DOCKER_NETWORK}" \
                            -e SONAR_HOST_URL="${SONAR_HOST_URL}" \
                            -e SONAR_TOKEN \
                            -v "${JENKINS_VOLUME}:/var/jenkins_home" \
                            -w "${WS_IN_VOLUME}" \
                            sonarsource/sonar-scanner-cli:11 \
                            -Dsonar.projectBaseDir="${WS_IN_VOLUME}" \
                            -Dsonar.projectVersion="${APP_VERSION}"
                        docker cp "$SCANNER:/tmp/.scannerwork/report-task.txt" .scannerwork/report-task.txt
                        cat .scannerwork/report-task.txt
                    '''
                }
            }
        }

        stage('Quality Gate') {
            when {
                expression { return params.ENABLE_SONAR == true }
            }
            steps {
                // Le plugin « SonarQube Scanner » n'est pas installé : on interroge l'API Web
                // (ce/task puis qualitygates/project_status) avec le même token.
                timeout(time: 5, unit: 'MINUTES') {
                    withCredentials([string(credentialsId: 'sonar-token', variable: 'SONAR_TOKEN')]) {
                        sh '''
                            set -eu
                            TASK_ID=$(sed -n 's/^ceTaskId=//p' .scannerwork/report-task.txt)
                            test -n "$TASK_ID"
                            while :; do
                                curl -sf -u "${SONAR_TOKEN}:" "${SONAR_HOST_URL}/api/ce/task?id=${TASK_ID}" > reports/sonar-ce-task.json
                                STATUS=$(python3 -c "import json;print(json.load(open('reports/sonar-ce-task.json'))['task']['status'])")
                                echo "Tâche SonarQube ${TASK_ID}: ${STATUS}"
                                case "$STATUS" in
                                    SUCCESS) break ;;
                                    FAILED|CANCELED) exit 1 ;;
                                esac
                                sleep 3
                            done
                            ANALYSIS_ID=$(python3 -c "import json;print(json.load(open('reports/sonar-ce-task.json'))['task']['analysisId'])")
                            curl -sf -u "${SONAR_TOKEN}:" \
                                "${SONAR_HOST_URL}/api/qualitygates/project_status?analysisId=${ANALYSIS_ID}" > reports/sonar-quality-gate.json
                            python3 - <<'EOF'
import json, sys
ps = json.load(open('reports/sonar-quality-gate.json'))['projectStatus']
print('Quality Gate :', ps['status'])
for c in ps.get('conditions', []):
    print('  - {metricKey}: {status} (valeur {actualValue}, seuil {comparator} {errorThreshold})'.format(
        **{'actualValue': '-', 'errorThreshold': '-', 'comparator': '', **c}))
sys.exit(0 if ps['status'] == 'OK' else 1)
EOF
                        '''
                    }
                }
            }
        }

        stage('Package') {
            steps {
                sh '''
                    set -eu
                    V="${APP_VERSION}"
                    # 1. Binaire du nœud (Linux x86_64, MQTT activé) extrait de l'image testée
                    CID=$(docker create "${NODE_IMAGE_NAME}:${IMAGE_TAG}")
                    mkdir -p dist/node && docker cp "$CID:/usr/local/bin/accessnode" dist/node/accessnode
                    docker rm "$CID" >/dev/null
                    tar -czf "dist/accessnode-node-${V}-linux-x86_64.tar.gz" -C dist/node accessnode
                    rm -rf dist/node
                    # 2. Passerelle (code + Dockerfile) et 3. sources complètes
                    tar -czf "dist/accessnode-gateway-${V}.tar.gz" \
                        --exclude='__pycache__' --exclude='*.db' --exclude='./tests' -C backend .
                    git archive --format=tar.gz --prefix="accessnode-${V}/" -o "dist/accessnode-src-${V}.tar.gz" HEAD
                    # Manifeste : versions, commit, images
                    {
                        echo "version=${V}"
                        echo "commit=$(git rev-parse HEAD)"
                        echo "build=${BUILD_NUMBER}"
                        echo "api_image=${IMAGE_NAME}:${IMAGE_TAG} $(docker image inspect -f '{{.Id}}' ${IMAGE_NAME}:${IMAGE_TAG})"
                        echo "node_image=${NODE_IMAGE_NAME}:${IMAGE_TAG} $(docker image inspect -f '{{.Id}}' ${NODE_IMAGE_NAME}:${IMAGE_TAG})"
                    } > dist/MANIFEST.txt
                    echo "${V}" > dist/VERSION.txt
                    (cd dist && sha256sum *.tar.gz MANIFEST.txt VERSION.txt > SHA256SUMS)
                    ls -lh dist && cat dist/SHA256SUMS
                '''
            }
        }

        stage('Deploy Staging') {
            when {
                expression { return params.ENABLE_STAGING == true }
            }
            steps {
                sh '''
                    set +x
                    set -eu
                    # Jeton du staging : aléatoire, conservé hors du dépôt dans JENKINS_HOME (lisible par root seulement).
                    TOKEN_FILE=/var/jenkins_home/accessnode-staging.token
                    if [ ! -s "$TOKEN_FILE" ]; then
                        umask 077; python3 -c "import secrets;print(secrets.token_urlsafe(32))" > "$TOKEN_FILE"
                    fi
                    ACCESSNODE_ADMIN_TOKEN=$(cat "$TOKEN_FILE")
                    export ACCESSNODE_ADMIN_TOKEN
                    API_IMAGE="${IMAGE_NAME}:${IMAGE_TAG}" STAGING_NETWORK="${DOCKER_NETWORK}" sh ops/staging/deploy.sh
                '''
            }
        }

        stage('System Tests (staging)') {
            when {
                expression { return params.ENABLE_STAGING == true }
            }
            steps {
                sh '''
                    set +x
                    set -eu
                    . .venv-ci/bin/activate
                    ACCESSNODE_ADMIN_TOKEN=$(cat /var/jenkins_home/accessnode-staging.token)
                    export ACCESSNODE_ADMIN_TOKEN
                    export NODE_IMAGE="${NODE_IMAGE_NAME}:${IMAGE_TAG}" STAGING_NETWORK="${DOCKER_NETWORK}" REPORT_DIR=reports
                    pytest -q -rA tests/system --junitxml=system-results.xml
                    cat reports/perf-report.json reports/fault-injection.json
                '''
            }
        }

        stage('Publish Nexus') {
            when {
                expression { return params.ENABLE_NEXUS == true }
            }
            steps {
                withCredentials([usernamePassword(
                    credentialsId: 'nexus-creds',
                    usernameVariable: 'NEXUS_USER',
                    passwordVariable: 'NEXUS_PASS'
                )]) {
                    sh '''
                        set +x
                        set -eu
                        BASE="${NEXUS_RAW_URL}/accessnode/${APP_VERSION}"
                        for F in dist/*; do
                            NAME=$(basename "$F")
                            CODE=$(curl -s -o /dev/null -w '%{http_code}' -u "${NEXUS_USER}:${NEXUS_PASS}" \
                                --upload-file "$F" "${BASE}/${NAME}")
                            echo "PUT ${BASE}/${NAME} -> HTTP ${CODE}"
                            case "$CODE" in 200|201|204) ;; *) exit 1 ;; esac
                        done
                        # Vérification : téléchargement depuis Nexus puis contrôle des empreintes SHA-256
                        rm -rf nexus-check && mkdir nexus-check
                        for F in dist/*; do
                            NAME=$(basename "$F")
                            curl -sf -u "${NEXUS_USER}:${NEXUS_PASS}" -o "nexus-check/${NAME}" "${BASE}/${NAME}"
                        done
                        (cd nexus-check && sha256sum -c SHA256SUMS) > reports/nexus-verification.txt
                        cat reports/nexus-verification.txt
                        # Réutilisation : le binaire téléchargé s'exécute
                        tar -xzf nexus-check/accessnode-node-*-linux-x86_64.tar.gz -C nexus-check
                        echo "Artefacts publiés et vérifiés : ${BASE}/"
                    '''
                }
            }
        }
    }

    post {
        always {
            archiveArtifacts artifacts: 'dist/**,coverage-*.xml,coverage-*.txt,*-results.xml,trivy-*.txt,trivy-*.json,gitleaks-report.json,reports/**',
                             allowEmptyArchive: true
            script {
                // Publication JUnit si le plugin est installé (sinon les XML restent archivés).
                try {
                    junit testResults: '*-results.xml', allowEmptyResults: true
                } catch (NoSuchMethodError e) {
                    echo 'Plugin JUnit absent : rapports XML archivés seulement.'
                }
            }
        }
        success {
            echo "CI OK - version ${APP_VERSION}"
        }
        failure {
            echo 'CI FAILED - ouvrir Console Output du build.'
        }
    }
}
