import json
import sys
import uuid
from pathlib import Path
from types import SimpleNamespace
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import store
from fastapi.testclient import TestClient
from main import app, on_connect, on_message
import pytest

TOKEN='example-test-token'
AUTH={'X-Admin-Token':TOKEN}

@pytest.fixture(autouse=True)
def temp_db(tmp_path,monkeypatch):
    monkeypatch.setattr(store,'DB_PATH',tmp_path/'test.db')
    monkeypatch.setenv('ACCESSNODE_MQTT_ENABLED','0')
    monkeypatch.setenv('ACCESSNODE_ADMIN_TOKEN',TOKEN)
    store.init_db()

def sample():
    return {'version':1,'event_id':str(uuid.uuid4()),'badge_id':'RFID-001',
            'decision':'ACCESS_GRANTED','timestamp':'2026-11-24T00:00:00Z','door_state':'closed'}

def test_insert_and_deduplicate():
    obj=sample()
    assert store.store_event(obj) is True
    assert store.store_event(obj) is False
    assert store.totals()=={'total':1,'allowed':1,'denied':0}

def test_bad_json_rejected():
    item=sample();item['version']=2
    with pytest.raises(ValueError):store.store_event(item)
    item=sample();item.pop('door_state')
    with pytest.raises(ValueError):store.store_event(item)
    item=sample();item['event_id']='incorrect'
    with pytest.raises(ValueError):store.store_event(item)

def test_api():
    with TestClient(app) as client:
        assert client.get('/health').json()=={'status':'ok'}
        assert client.get('/events',headers=AUTH).json()==[]
        store.store_event(sample())
        assert len(client.get('/events',headers=AUTH).json())==1
        assert client.get('/stats',headers=AUTH).json()['total']==1
        assert client.get('/dashboard').status_code==200
        assert client.get('/metrics').status_code==200

def test_protected_api(monkeypatch):
    monkeypatch.setenv('ACCESSNODE_ADMIN_TOKEN','example-test-token')
    with TestClient(app) as client:
        assert client.get('/events').status_code==401
        assert client.get('/events',headers={'X-Admin-Token':'example-test-token'}).status_code==200

def test_validation_edge_cases():
    item=sample(); item['badge_id']='bad badge!'
    with pytest.raises(ValueError): store.store_event(item)
    item=sample(); item['decision']='NOPE'
    with pytest.raises(ValueError): store.store_event(item)
    item=sample(); item['door_state']='ajar'
    with pytest.raises(ValueError): store.store_event(item)
    item=sample(); item['timestamp']='not-a-date'
    with pytest.raises(ValueError): store.store_event(item)
    item=sample(); item['timestamp']='2026-11-24T00:00:00'
    with pytest.raises(ValueError): store.store_event(item)
    item=sample(); item['timestamp']='2026-11-24T00:00:00+02:00'
    with pytest.raises(ValueError): store.store_event(item)
    with pytest.raises(ValueError): store.store_event('x')

def test_fetch_filter_and_home():
    granted=sample()
    denied=sample(); denied['event_id']=str(uuid.uuid4()); denied['decision']='BADGE_REVOKED'
    assert store.store_event(granted)
    assert store.store_event(denied)
    assert len(store.fetch_events(decision='BADGE_REVOKED'))==1
    with TestClient(app) as client:
        assert client.get('/').json()['dashboard']=='/dashboard'
        assert client.get('/events',params={'decision':'NOPE'},headers=AUTH).status_code==422
        assert len(client.get('/events',params={'decision':'BADGE_REVOKED'},headers=AUTH).json())==1

def test_invalid_field_types():
    item=sample(); item['badge_id']=123
    with pytest.raises(ValueError): store.store_event(item)

def test_mqtt_handlers():
    class FakeClient:
        def __init__(self):
            self.topics=[]
        def subscribe(self, topic, qos=0):
            self.topics.append((topic,qos))

    client=FakeClient()
    on_connect(client, None, None, 0, None)
    assert client.topics==[('accessnode/events',1)]
    on_connect(client, None, None, 5, None)

    payload=json.dumps(sample()).encode()
    on_message(client, None, SimpleNamespace(payload=payload))
    on_message(client, None, SimpleNamespace(payload=payload))  # duplicate
    on_message(client, None, SimpleNamespace(payload=b'{'))     # bad json
    bad=sample(); bad['version']=9
    on_message(client, None, SimpleNamespace(payload=json.dumps(bad).encode()))


# ---------------------------------------------------------------------------
# Tests added for the final validation campaign (ids used in the traceability
# matrix: UP-xx = unit tests of the Python gateway).
# ---------------------------------------------------------------------------
import main
from prometheus_client import REGISTRY


def metric(name, **labels):
    value = REGISTRY.get_sample_value(name, labels)
    return 0.0 if value is None else value


@pytest.mark.req('REQ-S02')
def test_up_auth_matrix(monkeypatch):
    """UP-06 - partitions: no token / wrong / malformed / X-Admin-Token / Bearer."""
    with TestClient(app) as client:
        for route in ('/events', '/stats'):
            assert client.get(route).status_code == 401
            assert client.get(route, headers={'X-Admin-Token': 'wrong'}).status_code == 401
            assert client.get(route, headers={'Authorization': 'Basic abc'}).status_code == 401
            assert client.get(route, headers={'Authorization': 'Bearer '}).status_code == 401
            assert client.get(route, headers=AUTH).status_code == 200
            assert client.get(route, headers={'Authorization': 'Bearer ' + TOKEN}).status_code == 200
        r = client.get('/events')
        assert r.headers['www-authenticate'] == 'Bearer'
        # public routes stay public
        assert client.get('/health').status_code == 200
        assert client.get('/metrics').status_code == 200


@pytest.mark.req('REQ-S02', 'REQ-S03')
def test_up_fail_closed_without_server_token(monkeypatch):
    """UP-09 - no token configured on the server: journal unavailable, never open."""
    monkeypatch.delenv('ACCESSNODE_ADMIN_TOKEN')
    with TestClient(app) as client:
        assert client.get('/events').status_code == 503
        assert client.get('/events', headers=AUTH).status_code == 503
        assert client.get('/stats').status_code == 503


@pytest.mark.req('REQ-F08')
def test_up_limit_boundaries_and_order():
    """UP-05 - limit boundaries 0/1/1000/1001 and newest-first ordering."""
    ids = []
    for i in range(60):
        item = sample(); item['badge_id'] = f'RFID-{i:03d}'
        ids.append(item['badge_id']); store.store_event(item)
    with TestClient(app) as client:
        assert client.get('/events', params={'limit': 0}, headers=AUTH).status_code == 422
        assert client.get('/events', params={'limit': 1001}, headers=AUTH).status_code == 422
        one = client.get('/events', params={'limit': 1}, headers=AUTH).json()
        assert [e['badge_id'] for e in one] == [store.pseudonymize('RFID-059')]
        fifty = client.get('/events', params={'limit': 50}, headers=AUTH).json()
        assert [e['badge_id'] for e in fifty] == [store.pseudonymize(i) for i in reversed(ids)][:50]
        assert len(client.get('/events', params={'limit': 1000}, headers=AUTH).json()) == 60


@pytest.mark.req('REQ-F09', 'REQ-F10', 'REQ-N03')
def test_up_metrics_counters():
    """UP-07 - stored / duplicate / rejected counters and decision counters move as expected."""
    before = {r: metric('accessnode_mqtt_messages_total', result=r) for r in ('stored', 'duplicate', 'rejected')}
    granted = metric('accessnode_access_decisions_total', decision='ACCESS_GRANTED')
    unknown = metric('accessnode_access_decisions_total', decision='BADGE_UNKNOWN')
    g = [sample() for _ in range(3)]
    u = sample(); u['decision'] = 'BADGE_UNKNOWN'
    for item in g + [u, g[0]]:                       # g[0] twice -> duplicate
        on_message(None, None, SimpleNamespace(payload=json.dumps(item).encode()))
    on_message(None, None, SimpleNamespace(payload=b'\xff\xfe'))   # not UTF-8
    assert metric('accessnode_mqtt_messages_total', result='stored') - before['stored'] == 4
    assert metric('accessnode_mqtt_messages_total', result='duplicate') - before['duplicate'] == 1
    assert metric('accessnode_mqtt_messages_total', result='rejected') - before['rejected'] == 1
    assert metric('accessnode_access_decisions_total', decision='ACCESS_GRANTED') - granted == 3
    assert metric('accessnode_access_decisions_total', decision='BADGE_UNKNOWN') - unknown == 1
    assert metric('accessnode_last_event_timestamp_seconds') > 0
    assert metric('accessnode_ingest_latency_seconds_count') >= 6
    with TestClient(app) as client:
        body = client.get('/metrics').text
    assert 'accessnode_ingest_latency_seconds_bucket' in body
    assert 'accessnode_mqtt_connected' in body


BASE = {'version': 1, 'event_id': '550e8400-e29b-41d4-a716-446655440001', 'badge_id': 'RFID-001',
        'decision': 'ACCESS_GRANTED', 'timestamp': '2026-11-27T12:30:00Z', 'door_state': 'closed'}


@pytest.mark.req('REQ-F10')
@pytest.mark.parametrize('payload', [
    b'', b'null', b'[]', b'"text"', b'{"version":1}', b'{' * 10000,
    json.dumps({**BASE, 'version': True}).encode(),
    json.dumps({**BASE, 'event_id': '550E8400E29B41D4A716446655440001'}).encode(),
    json.dumps({**BASE, 'badge_id': 'A' * 65}).encode(),
    json.dumps({**BASE, 'decision': 'access_granted'}).encode(),
    json.dumps({**BASE, 'timestamp': 12345}).encode(),
], ids=['empty', 'null', 'array', 'string', 'missing-fields', 'deep-nesting', 'version-bool',
        'uuid-no-dashes', 'badge-65-chars', 'decision-lowercase', 'timestamp-int'])
def test_up_malformed_frames_rejected(payload):
    """UP-02..04 - fuzz-like malformed frames: rejected, nothing stored, no crash."""
    before = metric('accessnode_mqtt_messages_total', result='rejected')
    on_message(None, None, SimpleNamespace(payload=payload))
    assert metric('accessnode_mqtt_messages_total', result='rejected') == before + 1
    assert store.totals()['total'] == 0


@pytest.mark.req('REQ-F07', 'REQ-N03')
def test_up_extra_fields_ignored_and_dedup_case_insensitive_uuid():
    item = sample(); item['extra'] = 'ignored'
    assert store.store_event(item) is True
    row = store.fetch_events()[0]
    assert 'extra' not in row and row['event_id'] == item['event_id']
    # INC-04: the same UUID in upper case used to create a second journal entry.
    same = dict(item); same['event_id'] = item['event_id'].upper()
    assert store.store_event(same) is False
    assert store.totals()['total'] == 1


@pytest.mark.req('REQ-N02')
def test_up_database_unavailable_counted_as_error(monkeypatch, tmp_path):
    """Robustness: SQLite unavailable -> 'error' counter, handler does not crash."""
    blocker = tmp_path / 'not-a-dir'
    blocker.write_text('x')
    monkeypatch.setattr(store, 'DB_PATH', blocker / 'db.sqlite')
    before = metric('accessnode_mqtt_messages_total', result='error')
    on_message(None, None, SimpleNamespace(payload=json.dumps(sample()).encode()))
    assert metric('accessnode_mqtt_messages_total', result='error') == before + 1


@pytest.mark.req('REQ-N03')
def test_up_store_survives_db_file_removal(tmp_path, monkeypatch):
    """Robustness: DB file deleted at runtime -> schema recreated on next write."""
    db = tmp_path / 'gone.db'
    monkeypatch.setattr(store, 'DB_PATH', db)
    assert store.store_event(sample())
    db.unlink()
    assert store.store_event(sample())
    assert store.totals()['total'] == 1


@pytest.mark.req('REQ-S01', 'REQ-N02')
def test_up_mqtt_lifecycle(monkeypatch):
    """MQTT client: async connect (retries if broker down), gauge on connect/disconnect."""
    calls = []

    class FakeMqtt:
        def __init__(self, *a, **k): calls.append(('init', k.get('client_id')))
        def reconnect_delay_set(self, **k): calls.append(('delay', k))
        def connect_async(self, host, port, keepalive): calls.append(('connect', host, port))
        def loop_start(self): calls.append(('loop_start',))
        def disconnect(self): calls.append(('disconnect',))
        def loop_stop(self): calls.append(('loop_stop',))

    monkeypatch.setattr(main.mqtt, 'Client', FakeMqtt)
    monkeypatch.setenv('ACCESSNODE_MQTT_ENABLED', '1')
    monkeypatch.setenv('ACCESSNODE_MQTT_HOST', 'broker.test')
    monkeypatch.setenv('ACCESSNODE_MQTT_PORT', '1999')
    with TestClient(app) as client:
        assert client.get('/health').status_code == 200
        assert metric('accessnode_mqtt_connected') == 0
    assert ('connect', 'broker.test', 1999) in calls
    assert calls[-2:] == [('disconnect',), ('loop_stop',)]

    class Sub:
        def subscribe(self, topic, qos=0): pass
    main.on_connect(Sub(), None, None, 0, None)
    assert metric('accessnode_mqtt_connected') == 1
    main.on_disconnect(Sub(), None, None, 7, None)
    assert metric('accessnode_mqtt_connected') == 0


def test_dashboard_requires_token_client_side():
    with TestClient(app) as client:
        html = client.get('/dashboard').text
    assert 'X-Admin-Token' in html and 'type="password"' in html


@pytest.mark.req('REQ-F09', 'REQ-N04')
def test_up_metric_series_exist_at_zero():
    """INC-08: every series exists from startup so increase() sees the first rejection."""
    with TestClient(app) as client:
        body = client.get('/metrics').text
    for result in ('stored', 'duplicate', 'rejected', 'error'):
        assert f'accessnode_mqtt_messages_total{{result="{result}"}}' in body
    for decision in store.ALLOWED_DECISIONS:
        assert f'accessnode_access_decisions_total{{decision="{decision}"}}' in body


@pytest.mark.req('REQ-F07')
def test_up_badge_is_pseudonymized(monkeypatch):
    store.store_event(sample())
    row = store.fetch_events(limit=1)[0]
    assert row['badge_id'] == store.pseudonymize('RFID-001')
    assert 'RFID-001' not in row['badge_id']
    assert store.pseudonymize('RFID-001') != store.pseudonymize('RFID-002')
    monkeypatch.setenv('ACCESSNODE_PSEUDONYM_KEY', 'another-test-key')
    assert store.pseudonymize('RFID-001') != row['badge_id']
    monkeypatch.delenv('ACCESSNODE_PSEUDONYM_KEY')
    monkeypatch.delenv('ACCESSNODE_ADMIN_TOKEN')
    assert store.pseudonymize('RFID-001').startswith('B-')


@pytest.mark.req('REQ-N04')
def test_up_supervision_has_four_panels_and_two_alerts():
    ops = Path(__file__).resolve().parents[2] / 'ops' / 'grafana'
    dashboard = json.loads((ops / 'dashboards' / 'accessnode-overview.json').read_text(encoding='utf-8'))
    rules = (ops / 'provisioning' / 'alerting' / 'accessnode-rules.yml').read_text(encoding='utf-8')
    assert len(dashboard['panels']) >= 4
    assert rules.count('title:') >= 2
