pipeline {
    agent any

    options {
        disableConcurrentBuilds()
        buildDiscarder(logRotator(numToKeepStr: '20'))
    }

    parameters {
        booleanParam(name: 'ENABLE_SONAR', defaultValue: false, description: 'Analyse SonarQube + Quality Gate')
        booleanParam(name: 'ENABLE_NEXUS', defaultValue: false, description: 'Publication artefact vers Nexus')
        booleanParam(name: 'FAIL_ON_TRIVY', defaultValue: false, description: 'Echouer si Trivy trouve HIGH/CRITICAL')
    }

    environment {
        PYTHON_IMAGE    = 'python:3.12-bookworm'
        COVERAGE_MIN    = '80'
        IMAGE_NAME      = 'accessnode-api'
        IMAGE_TAG       = "${BUILD_NUMBER}"
        SONAR_HOST_URL  = 'http://sonarqube:9000'
        NEXUS_RAW_URL   = 'http://nexus:8081/repository/accessnode-raw'
        DOCKER_NETWORK  = 'devops_default'
        // Volume nommé du compose (docker-in-docker) : pas $PWD hôte
        JENKINS_VOLUME  = 'devops_jenkins_home'
        WS_IN_VOLUME    = "/var/jenkins_home/workspace/${JOB_NAME}"
    }

    stages {
        stage('Checkout') {
            steps {
                checkout scm
                sh 'ls -la && test -f CMakeLists.txt'
            }
        }

        stage('Build C++') {
            steps {
                sh '''
                    set -eu
                    docker run --rm \
                        -v "${JENKINS_VOLUME}:/var/jenkins_home" \
                        -w "${WS_IN_VOLUME}" \
                        "${PYTHON_IMAGE}" \
                        bash -lc '
                            set -eu
                            apt-get update
                            apt-get install -y --no-install-recommends cmake g++ make gcovr
                            test -f CMakeLists.txt
                            cmake -S . -B build-ci -DCMAKE_BUILD_TYPE=Debug -DACCESSNODE_COVERAGE=ON
                            cmake --build build-ci --parallel 2
                        '
                '''
            }
        }

        stage('Test C++ + Coverage') {
            steps {
                sh '''
                    set -eu
                    docker run --rm \
                        -v "${JENKINS_VOLUME}:/var/jenkins_home" \
                        -w "${WS_IN_VOLUME}" \
                        -e COVERAGE_MIN="${COVERAGE_MIN}" \
                        "${PYTHON_IMAGE}" \
                        bash -lc '
                            set -eu
                            apt-get update >/dev/null
                            apt-get install -y --no-install-recommends gcovr >/dev/null
                            ctest --test-dir build-ci --output-on-failure --output-junit cpp-results.xml
                            cp -f build-ci/cpp-results.xml cpp-results.xml
                            gcovr -r . build-ci \
                                --filter=src/access_node.cpp \
                                --xml coverage-cpp.xml \
                                --txt coverage-cpp.txt \
                                --fail-under-line "${COVERAGE_MIN}"
                            echo "===== Couverture C++ ====="
                            cat coverage-cpp.txt
                        '
                '''
            }
        }

        stage('Test Python + Coverage') {
            steps {
                sh '''
                    set -eu
                    docker run --rm \
                        -v "${JENKINS_VOLUME}:/var/jenkins_home" \
                        -w "${WS_IN_VOLUME}/backend" \
                        -e COVERAGE_MIN="${COVERAGE_MIN}" \
                        -e ACCESSNODE_MQTT_ENABLED=0 \
                        "${PYTHON_IMAGE}" \
                        bash -lc '
                            set -eu
                            python -m pip install --no-cache-dir -r requirements.txt pytest pytest-cov
                            python -m pytest -q tests \
                                --junitxml=../python-results.xml \
                                --cov=. \
                                --cov-config=../.coveragerc \
                                --cov-report=xml:../coverage-python.xml \
                                --cov-report=term-missing \
                                --cov-fail-under="${COVERAGE_MIN}"
                        '
                '''
            }
        }

        stage('Secret Scan (Gitleaks)') {
            steps {
                sh '''
                    set -eu
                    docker run --rm \
                        -v "${JENKINS_VOLUME}:/var/jenkins_home" \
                        -w "${WS_IN_VOLUME}" \
                        zricethezav/gitleaks:v8.18.4 \
                        detect --source="${WS_IN_VOLUME}" --verbose --redact \
                        --report-path="${WS_IN_VOLUME}/gitleaks-report.json" \
                        --report-format=json
                '''
            }
        }

        stage('Vulnerability Scan (Trivy)') {
            steps {
                script {
                    def trivyExit = params.FAIL_ON_TRIVY ? '1' : '0'
                    withEnv(["TRIVY_EXIT=${trivyExit}"]) {
                        sh '''
                            set -eu
                            docker run --rm \
                                -v "${JENKINS_VOLUME}:/var/jenkins_home:ro" \
                                -v trivy-cache:/root/.cache/ \
                                aquasec/trivy:0.58.1 \
                                fs --severity HIGH,CRITICAL \
                                --exit-code 0 \
                                --format table \
                                "${WS_IN_VOLUME}" | tee trivy-fs.txt

                            docker build -t "${IMAGE_NAME}:${IMAGE_TAG}" ./backend

                            docker run --rm \
                                -v /var/run/docker.sock:/var/run/docker.sock \
                                -v trivy-cache:/root/.cache/ \
                                aquasec/trivy:0.58.1 \
                                image --severity HIGH,CRITICAL \
                                --exit-code "${TRIVY_EXIT}" \
                                --format table \
                                "${IMAGE_NAME}:${IMAGE_TAG}" | tee trivy-image.txt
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
                        docker run --rm \
                            --network "${DOCKER_NETWORK}" \
                            -e SONAR_HOST_URL="${SONAR_HOST_URL}" \
                            -e SONAR_TOKEN="${SONAR_TOKEN}" \
                            -v "${JENKINS_VOLUME}:/var/jenkins_home" \
                            -w "${WS_IN_VOLUME}" \
                            sonarsource/sonar-scanner-cli:11 \
                            -Dsonar.projectBaseDir="${WS_IN_VOLUME}"
                    '''
                }
            }
        }

        stage('Quality Gate') {
            when {
                expression { return params.ENABLE_SONAR == true }
            }
            steps {
                timeout(time: 5, unit: 'MINUTES') {
                    waitForQualityGate abortPipeline: true
                }
            }
        }

        stage('Package') {
            steps {
                sh '''
                    set -eu
                    mkdir -p dist
                    tar -czf "dist/accessnode-${BUILD_NUMBER}.tar.gz" \
                        --exclude=./build --exclude=./build-ci --exclude=./.git \
                        --exclude=./backend/.venv --exclude=./dist \
                        --exclude=*.db \
                        .
                    echo "${BUILD_NUMBER}" > dist/VERSION.txt
                    ls -lh dist
                '''
                archiveArtifacts artifacts: 'dist/**,coverage-*.xml,coverage-*.txt,*-results.xml,trivy-*.txt,gitleaks-report.json',
                                 allowEmptyArchive: true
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
                        set -eu
                        ARTIFACT="dist/accessnode-${BUILD_NUMBER}.tar.gz"
                        curl -sfu "${NEXUS_USER}:${NEXUS_PASS}" \
                            --upload-file "${ARTIFACT}" \
                            "${NEXUS_RAW_URL}/accessnode/${BUILD_NUMBER}/$(basename "${ARTIFACT}")"
                        echo "Published -> ${NEXUS_RAW_URL}/accessnode/${BUILD_NUMBER}/"
                    '''
                }
            }
        }
    }

    post {
        success {
            echo "CI OK - couverture >= ${COVERAGE_MIN}%, scans executes, artefacts archives."
        }
        failure {
            echo 'CI FAILED - voir Test/Coverage, Gitleaks, SonarQube ou Nexus.'
        }
    }
}
