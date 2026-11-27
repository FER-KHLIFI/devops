import json
import os
import sys
import uuid
from pathlib import Path
from types import SimpleNamespace
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import store
from fastapi.testclient import TestClient
from main import app, on_connect, on_message
import pytest

@pytest.fixture(autouse=True)
def temp_db(tmp_path,monkeypatch):
    monkeypatch.setattr(store,'DB_PATH',tmp_path/'test.db')
    monkeypatch.setenv('ACCESSNODE_MQTT_ENABLED','0')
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
        assert client.get('/events').json()==[]
        store.store_event(sample())
        assert len(client.get('/events').json())==1
        assert client.get('/stats').json()['total']==1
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
        assert client.get('/events',params={'decision':'NOPE'}).status_code==422
        assert len(client.get('/events',params={'decision':'BADGE_REVOKED'}).json())==1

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
