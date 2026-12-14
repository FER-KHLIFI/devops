# AccessNode node (C++17) built with MQTT support, used in staging and system tests.
FROM debian:trixie-slim AS build
RUN apt-get update && apt-get install -y --no-install-recommends \
        cmake g++ make libmosquitto-dev \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /src
COPY CMakeLists.txt ./
COPY include ./include
COPY src ./src
COPY tests ./tests
# SIM-02 (needs a broker) is run by the CI stage ops/ci/test-cpp.sh.
RUN cmake -S . -B build -DCMAKE_BUILD_TYPE=Release -DACCESSNODE_WITH_MQTT=ON \
    && cmake --build build --parallel 2 \
    && ctest --test-dir build --output-on-failure

FROM debian:trixie-slim
RUN apt-get update && apt-get upgrade -y --no-install-recommends \
    && apt-get install -y --no-install-recommends libmosquitto1 \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --system --uid 10002 accessnode
COPY --from=build /src/build/accessnode /usr/local/bin/accessnode
USER accessnode
ENV ACCESSNODE_MQTT_HOST=mqtt ACCESSNODE_MQTT_PORT=1883
ENTRYPOINT ["/usr/local/bin/accessnode"]
