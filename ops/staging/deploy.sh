#!/bin/sh
# Deploy the AccessNode staging environment (broker + API) with plain `docker run`,
# so it works from the Jenkins container (Docker CLI only, no compose plugin).
# Only the two containers named below are replaced; the SQLite volume is kept.
#
# Required: API_IMAGE (e.g. accessnode-api:42), ACCESSNODE_ADMIN_TOKEN
# Optional: STAGING_NETWORK (default devops_default), STAGING_API_PORT (default 8002)
set -eu
NET="${STAGING_NETWORK:-devops_default}"
PORT="${STAGING_API_PORT:-8002}"
: "${API_IMAGE:?API_IMAGE is required}"
: "${ACCESSNODE_ADMIN_TOKEN:?ACCESSNODE_ADMIN_TOKEN is required}"

docker rm -f accessnode-staging-api accessnode-staging-mqtt >/dev/null 2>&1 || true

docker run -d --name accessnode-staging-mqtt --network "$NET" \
    --restart unless-stopped \
    eclipse-mosquitto:2 \
    sh -c 'printf "listener 1883 0.0.0.0\nallow_anonymous true\npersistence false\n" > /tmp/m.conf && exec mosquitto -c /tmp/m.conf' \
    >/dev/null

docker run -d --name accessnode-staging-api --network "$NET" \
    --restart unless-stopped \
    -p "127.0.0.1:${PORT}:8000" \
    -e ACCESSNODE_MQTT_HOST=accessnode-staging-mqtt \
    -e ACCESSNODE_ADMIN_TOKEN \
    -v accessnode_staging_db:/data \
    "$API_IMAGE" >/dev/null

# Readiness: /health must answer within 30 s (REQ-N02 / C-02).
i=0
until docker exec accessnode-staging-api python -c "import urllib.request;urllib.request.urlopen('http://127.0.0.1:8000/health',timeout=2)" >/dev/null 2>&1; do
    i=$((i+1))
    if [ "$i" -ge 30 ]; then
        echo "staging API not healthy after 30 s" >&2
        docker logs --tail 50 accessnode-staging-api >&2 || true
        exit 1
    fi
    sleep 1
done
echo "staging ready in ${i}s: http://127.0.0.1:${PORT} (network ${NET})"
