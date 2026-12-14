#!/bin/sh
# Build the node (with MQTT), run unit and simulator tests, enforce line coverage
# over every source file of src/. Runs inside the image of ops/ci/cpp.Dockerfile.
set -eu
COVERAGE_MIN="${COVERAGE_MIN:-80}"
mosquitto -p 1883 -d
cmake -S . -B build-ci -DCMAKE_BUILD_TYPE=Debug -DACCESSNODE_COVERAGE=ON \
      -DACCESSNODE_WITH_MQTT=ON -DACCESSNODE_BROKER_TESTS=ON -DCMAKE_CXX_FLAGS="-Wall -Wextra"
cmake --build build-ci --parallel 2
ctest --test-dir build-ci --output-on-failure --output-junit cpp-results.xml
cp -f build-ci/cpp-results.xml cpp-results.xml
gcovr -r . build-ci --filter src/ \
      --xml coverage-cpp.xml --txt coverage-cpp.txt --fail-under-line "${COVERAGE_MIN}"
echo "===== Couverture C++ ====="
cat coverage-cpp.txt
