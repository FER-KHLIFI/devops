import json
import logging
import os
import threading
from contextlib import asynccontextmanager
from pathlib import Path

import paho.mqtt.client as mqtt
from fastapi import Depends, FastAPI, Header, HTTPException, Query
from fastapi.responses import FileResponse, Response
from prometheus_client import Counter, generate_latest, CONTENT_TYPE_LATEST
from store import init_db, store_event, fetch_events, totals, ALLOWED_DECISIONS

logging.basicConfig(level=logging.INFO)
log=logging.getLogger('accessnode')
received=Counter('accessnode_mqtt_messages_total','MQTT messages by result',['result'])
access_decisions = Counter(
    'accessnode_access_decisions_total',
    'Access decisions by decision type',
    ['decision']
)
# Use ACCESSNODE_ADMIN_TOKEN when exposing API beyond localhost.
def require_admin(x_admin_token: str | None = Header(default=None)):
    token=os.getenv('ACCESSNODE_ADMIN_TOKEN')
    if token and x_admin_token != token:
        raise HTTPException(status_code=401, detail='Admin token required')

def on_connect(client, userdata, flags, reason_code, properties):
    if reason_code == 0:
        client.subscribe('accessnode/events', qos=1)
        log.info('MQTT connected and subscribed')
    else: log.error('MQTT connection refused: %s', reason_code)


def on_message(client, userdata, msg):
    try:
        data = json.loads(msg.payload.decode('utf-8'))
        created = store_event(data)

        if created:
            received.labels('stored').inc()
            decision = data['decision']
            access_decisions.labels(decision).inc()
            log.info('MQTT event stored: %s', decision)
        else:
            received.labels('duplicate').inc()
            log.info('MQTT duplicate event ignored')

    except (ValueError, UnicodeError, TypeError, KeyError) as exc:
        received.labels('rejected').inc()
        log.warning('MQTT event rejected: %s', exc)
    except Exception:
        received.labels('error').inc()
        log.exception('MQTT database error')

@asynccontextmanager
async def lifespan(app):
    init_db()
    client=None
    if os.getenv('ACCESSNODE_MQTT_ENABLED','1') == '1':
        client=mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,client_id='accessnode-api')
        client.on_connect=on_connect
        client.on_message=on_message
        try:
            client.connect(os.getenv('ACCESSNODE_MQTT_HOST','127.0.0.1'),int(os.getenv('ACCESSNODE_MQTT_PORT','1883')),60)
            client.loop_start()
        except OSError as exc:
            log.warning('MQTT unavailable at startup: %s', exc)
    yield
    if client is not None:
        client.disconnect()
        client.loop_stop()

app=FastAPI(title='AccessNode API',version='0.4',lifespan=lifespan)

@app.get('/')
def home(): return {'message':'AccessNode API fonctionne','dashboard':'/dashboard'}

@app.get('/health')
def health(): return {'status':'ok'}

@app.get('/events',dependencies=[Depends(require_admin)])
def events(limit:int=Query(default=200,ge=1,le=1000),decision:str|None=None):
    if decision and decision not in ALLOWED_DECISIONS:
        raise HTTPException(422,'Invalid decision')
    return fetch_events(limit,decision)

@app.get('/stats',dependencies=[Depends(require_admin)])
def stats(): return totals()

@app.get('/dashboard',include_in_schema=False)
def dashboard():
    return FileResponse(Path(__file__).resolve().parent/'static'/'dashboard.html')

@app.get('/metrics',include_in_schema=False)
def metrics(): return Response(generate_latest(),media_type=CONTENT_TYPE_LATEST)
