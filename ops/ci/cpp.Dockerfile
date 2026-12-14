# Toolchain of the C++ stages: build with MQTT, tests, broker, coverage, static analysis.
FROM debian:trixie-slim
RUN apt-get update && apt-get install -y --no-install-recommends \
        cmake g++ make gcovr cppcheck libmosquitto-dev mosquitto \
    && rm -rf /var/lib/apt/lists/*
