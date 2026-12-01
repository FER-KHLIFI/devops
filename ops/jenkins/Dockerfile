FROM jenkins/jenkins:lts-jdk17
USER root

ARG DOCKER_VERSION=27.3.1

# Outils CI natifs (plus de docker-in-docker pour build/test)
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        curl ca-certificates git \
        cmake g++ make gcovr \
        python3 python3-pip python3-venv \
    && curl -fsSL "https://download.docker.com/linux/static/stable/x86_64/docker-${DOCKER_VERSION}.tgz" \
        | tar -xz -C /usr/local/bin --strip-components=1 docker/docker \
    && chmod +x /usr/local/bin/docker \
    && ln -sf /usr/bin/python3 /usr/local/bin/python \
    && docker --version \
    && cmake --version \
    && python3 --version \
    && rm -rf /var/lib/apt/lists/*

USER root
