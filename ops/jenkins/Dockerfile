FROM jenkins/jenkins:lts-jdk17
USER root

# Docker CLI (static) pour docker run / build depuis les pipelines
ARG DOCKER_VERSION=27.3.1
RUN apt-get update \
    && apt-get install -y --no-install-recommends curl ca-certificates git \
    && curl -fsSL "https://download.docker.com/linux/static/stable/x86_64/docker-${DOCKER_VERSION}.tgz" \
        | tar -xz -C /usr/local/bin --strip-components=1 docker/docker \
    && chmod +x /usr/local/bin/docker \
    && docker --version \
    && rm -rf /var/lib/apt/lists/*

# Conteneur lancé en root (docker.sock) via compose
USER root
