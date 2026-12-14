"""Integration (IT-xx), system (ST-xx), fault-injection (FI-xx) and performance (PF-xx)
tests run against the deployed staging environment.

Environment:
  STAGING_API_URL         default http://accessnode-staging-api:8000
  STAGING_MQTT_HOST/PORT  default accessnode-staging-mqtt / 1883
  ACCESSNODE_ADMIN_TOKEN  admin token of the staging API (required)
  STAGING_NETWORK         docker network of staging (default devops_default)
  NODE_IMAGE              C++ node image with MQTT (IT-04), optional
  STAGING_API_CONTAINER / STAGING_MQTT_CONTAINER  names used for fault injection
  REPORT_DIR              where perf-report.json / fault-injection.json are written
Fault-injection tests stop and restart ONLY the staging containers.
"""
import hashlib
import hmac
import json
import os
import statistics
import subprocess
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

import httpx
import paho.mqtt.client as mqtt
import pytest

API = os.getenv('STAGING_API_URL', 'http://accessnode-staging-api:8000')
MQTT_HOST = os.getenv('STAGING_MQTT_HOST', 'accessnode-staging-mqtt')
MQTT_PORT = int(os.getenv('STAGING_MQTT_PORT', '1883'))
TOKEN = os.getenv('ACCESSNODE_ADMIN_TOKEN', '')
AUTH = {'X-Admin-Token': TOKEN}
NET = os.getenv('STAGING_NETWORK', 'devops_default')
API_CT = os.getenv('STAGING_API_CONTAINER', 'accessnode-staging-api')
MQTT_CT = os.getenv('STAGING_MQTT_CONTAINER', 'accessnode-staging-mqtt')
NODE_IMAGE = os.getenv('NODE_IMAGE', '')
REPORT_DIR = Path(os.getenv('REPORT_DIR', '.'))
TOPIC = 'accessnode/events'

pytestmark = pytest.mark.skipif(not TOKEN, reason='ACCESSNODE_ADMIN_TOKEN not set')


# ----------------------------------------------------------------------------- helpers
def pseudo(badge):
    """Same keyed pseudonym as the deployed API (the journal never stores badge ids)."""
    return 'B-' + hmac.new(TOKEN.encode(), badge.encode(), hashlib.sha256).hexdigest()[:16]


def now_utc():
    return datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def event(decision='ACCESS_GRANTED', badge='RFID-001', **extra):
    e = {'version': 1, 'event_id': str(uuid.uuid4()), 'badge_id': badge, 'decision': decision,
         'timestamp': now_utc(), 'door_state': 'closed'}
    e.update(extra)
    return e


class Publisher:
    def __init__(self):
        self.c = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=f'st-{uuid.uuid4().hex[:8]}')
        self.c.connect(MQTT_HOST, MQTT_PORT, 30)
        self.c.loop_start()

    def send(self, payload, wait=True):
        body = payload if isinstance(payload, (bytes, str)) else json.dumps(payload)
        info = self.c.publish(TOPIC, body, qos=1)
        if wait:
            info.wait_for_publish(5)
        return info

    def close(self):
        self.c.loop_stop()
        self.c.disconnect()


@pytest.fixture
def pub():
    p = Publisher()
    yield p
    p.close()


@pytest.fixture(scope='module')
def http():
    with httpx.Client(base_url=API, timeout=5) as c:
        yield c


def metrics(http):
    out = {}
    for line in http.get('/metrics').text.splitlines():
        if line and not line.startswith('#'):
            name, _, value = line.rpartition(' ')
            out[name] = float(value)
    return out


def wait_for(predicate, timeout=10.0, step=0.05):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        value = predicate()
        if value:
            return value
        time.sleep(step)
    return None


def find_event(http, event_id):
    rows = http.get('/events', params={'limit': 1000}, headers=AUTH).json()
    return next((r for r in rows if r['event_id'] == event_id), None)


def docker(*args, check=True, **kw):
    return subprocess.run(['docker', *args], check=check, capture_output=True, text=True, **kw)


def wait_healthy(http, timeout=30.0):
    def ok():
        try:
            return http.get('/health').status_code == 200
        except httpx.HTTPError:
            return False
    return wait_for(ok, timeout, 0.2)


def write_report(name, data):
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    path = REPORT_DIR / name
    existing = json.loads(path.read_text()) if path.exists() else {}
    existing.update(data)
    path.write_text(json.dumps(existing, indent=2, ensure_ascii=False))


# ----------------------------------------------------------------------------- smoke
@pytest.mark.req('REQ-C01', 'REQ-N02')
def test_st01_smoke_health_and_routes(http):
    assert wait_healthy(http), 'staging /health not 200 within 30 s'
    assert http.get('/').json()['dashboard'] == '/dashboard'
    assert http.get('/dashboard').status_code == 200
    m = metrics(http)
    assert 'accessnode_mqtt_connected' in m


@pytest.mark.req('REQ-S02', 'REQ-F08')
def test_st02_auth_on_deployed_api(http):
    assert http.get('/events').status_code == 401
    assert http.get('/stats', headers={'X-Admin-Token': 'wrong'}).status_code == 401
    assert http.get('/events', headers={'Authorization': 'Bearer ' + TOKEN}).status_code == 200
    assert http.get('/stats', headers=AUTH).status_code == 200


# ----------------------------------------------------------------------------- integration
@pytest.mark.req('REQ-F07', 'REQ-I01')
def test_it01_mqtt_to_api(http, pub):
    assert wait_for(lambda: metrics(http).get('accessnode_mqtt_connected') == 1.0, 30), 'API not subscribed'
    e = event()
    pub.send(e)
    row = wait_for(lambda: find_event(http, e['event_id']), 10)
    assert row and row['decision'] == 'ACCESS_GRANTED' and row['timestamp'] == e['timestamp']


@pytest.mark.req('REQ-N03', 'REQ-F01')
def test_it02_duplicates_replayed_100_times(http, pub):
    before = http.get('/stats', headers=AUTH).json()['total']
    events = [event(badge=f'DUP-{i:03d}') for i in range(100)]
    for _ in range(2):                       # each event published twice
        for e in events:
            pub.send(e, wait=False)
    pub.send(event(badge='DUP-END'))          # barrier
    assert wait_for(lambda: http.get('/stats', headers=AUTH).json()['total'] >= before + 101, 20)
    time.sleep(0.5)
    assert http.get('/stats', headers=AUTH).json()['total'] == before + 101


@pytest.mark.req('REQ-F10')
def test_it03_malformed_frames(http, pub):
    before = metrics(http).get('accessnode_mqtt_messages_total{result="rejected"}', 0.0)
    total = http.get('/stats', headers=AUTH).json()['total']
    bad = [b'{', b'null', json.dumps(event(version=2)), json.dumps(event(decision='OPEN_ALL')),
           json.dumps(event(badge='x; DROP TABLE')), json.dumps({**event(), 'timestamp': '2026-12-14T10:00:00+01:00'})]
    for b in bad:
        pub.send(b)
    assert wait_for(lambda: metrics(http).get('accessnode_mqtt_messages_total{result="rejected"}', 0) >= before + len(bad), 10)
    assert http.get('/stats', headers=AUTH).json()['total'] == total
    assert wait_healthy(http, 5)


@pytest.mark.req('REQ-F02', 'REQ-F03', 'REQ-I01', 'REQ-C01')
@pytest.mark.skipif(not NODE_IMAGE, reason='NODE_IMAGE not set')
def test_it04_cpp_node_end_to_end(http):
    """C++ node (simulated HAL) -> Mosquitto -> API -> SQLite."""
    script = 'badge RFID-001\ntime 1500\nbadge RFID-003\ntime 1500\nbadge ZZZ-404\ntime 1500\nbadge bad!id\nstatus\nquit\n'
    before = http.get('/stats', headers=AUTH).json()['total']
    r = docker('run', '--rm', '-i', '--network', NET, '-e', f'ACCESSNODE_MQTT_HOST={MQTT_HOST}',
               NODE_IMAGE, input=script, timeout=60)
    assert 'MQTT: connected' in r.stdout, r.stdout
    assert r.stdout.count('MQTT publish: sent') == 4, r.stdout
    assert wait_for(lambda: http.get('/stats', headers=AUTH).json()['total'] >= before + 4, 10)
    rows = http.get('/events', params={'limit': 4}, headers=AUTH).json()
    got = sorted((x['badge_id'], x['decision']) for x in rows)
    assert got == sorted((pseudo(badge), decision) for badge, decision in [
        ('RFID-001', 'ACCESS_GRANTED'), ('RFID-003', 'BADGE_REVOKED'),
        ('ZZZ-404', 'BADGE_UNKNOWN'), ('INVALID', 'BADGE_INVALID')])


# ----------------------------------------------------------------------------- fault injection
@pytest.mark.req('REQ-S01', 'REQ-N02')
def test_fi02_broker_outage_and_recovery(http, pub):
    """FI-02: broker stopped -> API stays up and reports disconnection; recovers after restart."""
    t0 = time.monotonic()
    docker('stop', '-t', '1', MQTT_CT)
    try:
        detected = wait_for(lambda: metrics(http).get('accessnode_mqtt_connected') == 0.0, 30, 0.2)
        detect_s = time.monotonic() - t0
        assert detected, 'disconnection not reported by accessnode_mqtt_connected'
        assert http.get('/health').status_code == 200
        assert http.get('/events', headers=AUTH).status_code == 200
    finally:
        docker('start', MQTT_CT)
    t1 = time.monotonic()
    assert wait_for(lambda: metrics(http).get('accessnode_mqtt_connected') == 1.0, 30, 0.2)
    reconnect_s = time.monotonic() - t1
    p = Publisher()
    try:
        e = event(badge='AFTER-OUTAGE')
        p.send(e)
        assert wait_for(lambda: find_event(http, e['event_id']), 10)
    finally:
        p.close()
    write_report('fault-injection.json', {'FI-02': {
        'detection_s': round(detect_s, 2), 'reconnect_s': round(reconnect_s, 2), 'status': 'PASS'}})


@pytest.mark.req('REQ-N02', 'REQ-F07')
def test_fi03_api_restart_under_30s_keeps_journal(http):
    """FI-03 / PF-03: API container restarted -> healthy in < 30 s, journal preserved."""
    before = http.get('/stats', headers=AUTH).json()['total']
    t0 = time.monotonic()
    docker('restart', '-t', '5', API_CT)
    assert wait_healthy(http, 30), 'API not healthy within 30 s after restart'
    restart_s = time.monotonic() - t0
    assert http.get('/stats', headers=AUTH).json()['total'] == before
    assert wait_for(lambda: metrics(http).get('accessnode_mqtt_connected') == 1.0, 30)
    write_report('fault-injection.json', {'FI-03': {'restart_to_healthy_s': round(restart_s, 2),
                                                    'events_before': before, 'status': 'PASS'}})
    write_report('perf-report.json', {'restart_to_healthy_s': round(restart_s, 2)})


# ----------------------------------------------------------------------------- performance
def pct(values, p):
    s = sorted(values)
    return s[min(len(s) - 1, int(round(p / 100 * len(s) + 0.5)) - 1)]


def summary(ms):
    return {'n': len(ms), 'mean_ms': round(statistics.mean(ms), 2), 'p50_ms': round(pct(ms, 50), 2),
            'p95_ms': round(pct(ms, 95), 2), 'p99_ms': round(pct(ms, 99), 2), 'max_ms': round(max(ms), 2)}


@pytest.mark.req('REQ-N01')
def test_pf01_api_latency_1000_requests(http):
    lat, errors = [], 0
    t0 = time.perf_counter()
    for i in range(1000):
        s = time.perf_counter()
        r = http.get('/events', params={'limit': 50}, headers=AUTH) if i % 2 else http.get('/stats', headers=AUTH)
        lat.append((time.perf_counter() - s) * 1000)
        errors += r.status_code != 200
    elapsed = time.perf_counter() - t0
    res = summary(lat) | {'throughput_rps': round(1000 / elapsed, 1), 'error_rate': errors / 1000}
    write_report('perf-report.json', {'api_latency': res})
    assert errors == 0
    assert res['p95_ms'] < 500


@pytest.mark.req('REQ-N01', 'REQ-N03')
def test_pf02_mqtt_ingest_1000_events(http, pub):
    before = http.get('/stats', headers=AUTH).json()['total']
    rejected0 = metrics(http).get('accessnode_mqtt_messages_total{result="rejected"}', 0)
    t0 = time.perf_counter()
    for i in range(1000):
        pub.send(event(badge=f'PERF-{i:04d}', decision='ACCESS_GRANTED' if i % 3 else 'BADGE_UNKNOWN'), wait=False)
    ok = wait_for(lambda: http.get('/stats', headers=AUTH).json()['total'] >= before + 1000, 120, 0.1)
    elapsed = time.perf_counter() - t0
    stored = http.get('/stats', headers=AUTH).json()['total'] - before
    rejected = metrics(http).get('accessnode_mqtt_messages_total{result="rejected"}', 0) - rejected0
    res = {'events': 1000, 'stored': stored, 'rejected': rejected, 'elapsed_s': round(elapsed, 2),
           'throughput_eps': round(stored / elapsed, 1), 'error_rate': (1000 - stored) / 1000}
    write_report('perf-report.json', {'mqtt_ingest': res})
    assert ok and stored == 1000


@pytest.mark.req('REQ-N01')
def test_pf03_end_to_end_latency_200_events(http, pub):
    """Publish -> visible through the API, one event at a time (end-to-end latency)."""
    lat = []
    for i in range(200):
        e = event(badge=f'E2E-{i:03d}')
        s = time.perf_counter()
        pub.send(e)
        eid = e['event_id']
        assert wait_for(lambda eid=eid: http.get('/events', params={'limit': 1}, headers=AUTH).json()[0]['event_id'] == eid, 5, 0.002)
        lat.append((time.perf_counter() - s) * 1000)
    res = summary(lat)
    write_report('perf-report.json', {'end_to_end_latency': res})
    assert res['p95_ms'] < 500
