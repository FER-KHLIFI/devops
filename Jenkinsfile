
pipeline {
    agent {
        docker {
            image 'python:3.12-bookworm'
        }
    }

    options {
        timestamps()
    }

    stages {
        stage('Install Dependencies') {
            steps {
                sh '''
                    apt-get update
                    apt-get install -y --no-install-recommends \
                        cmake g++ make
                    python -m pip install --no-cache-dir \
                        -r backend/requirements.txt pytest
                '''
            }
        }

        stage('Build C++') {
            steps {
                sh '''
                    cmake -S . -B build-ci \
                        -DCMAKE_BUILD_TYPE=Debug
                    cmake --build build-ci --parallel 2
                '''
            }
        }

        stage('Test C++') {
            steps {
                sh '''
                    ctest --test-dir build-ci \
                        --output-on-failure \
                        --output-junit cpp-results.xml
                    cp build-ci/cpp-results.xml cpp-results.xml
                '''
            }
        }

        stage('Test Python') {
            steps {
                sh '''
                    cd backend
                    python -m pytest -q tests \
                        --junitxml=../python-results.xml
                '''
            }
        }
    }

    post {
        always {
            junit allowEmptyResults: true,
                  testResults: '*-results.xml'
        }
    }
}
