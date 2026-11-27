import os
import sys
import uuid
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import store
from fastapi.testclient import TestClient
from main import app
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
