import hmac
import json
import logging
import os
import time
from contextlib import asynccontextmanager
from pathlib import Path

import paho.mqtt.client as mqtt
from fastapi import Depends, FastAPI, Header, HTTPException, Query
from fastapi.responses import FileResponse, Response
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Gauge, Histogram, generate_latest
from store import ALLOWED_DECISIONS, fetch_events, init_db, store_event, totals

logging.basicConfig(level=logging.INFO)
log = logging.getLogger('accessnode')

MQTT_TOPIC = 'accessnode/events'

received = Counter('accessnode_mqtt_messages_total', 'MQTT messages by result', ['result'])
access_decisions = Counter(
    'accessnode_access_decisions_total',
    'Access decisions by decision type',
    ['decision']
)
ingest_latency = Histogram(
    'accessnode_ingest_latency_seconds',
    'Time spent validating and storing one MQTT message',
    buckets=(0.001, 0.0025, 0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0),
)
last_event = Gauge('accessnode_last_event_timestamp_seconds', 'Unix time of the last stored event')
mqtt_connected = Gauge('accessnode_mqtt_connected', '1 when the API is connected to the MQTT broker')

# Create every labelled series at 0 when the process starts. Without this, the first
# rejected message after a restart creates the series with value 1 and
# increase(...[5m]) returns 0, so the "rejets MQTT" alert never fires (INC-08).
for _result in ('stored', 'duplicate', 'rejected', 'error'):
    received.labels(_result)
for _decision in ALLOWED_DECISIONS:
    access_decisions.labels(_decision)


def require_admin(x_admin_token: str | None = Header(default=None),
                  authorization: str | None = Header(default=None)):
    """Protect the journal (REQ-S02 / ENF-02).

    Fail closed: if ACCESSNODE_ADMIN_TOKEN is not configured the protected
    routes are unavailable instead of being open to everybody.
    The token is accepted in ``X-Admin-Token`` or as ``Authorization: Bearer``.
    """
    expected = os.getenv('ACCESSNODE_ADMIN_TOKEN')
    if not expected:
        raise HTTPException(status_code=503, detail='Admin token not configured on the server')
    supplied = x_admin_token
    if supplied is None and authorization and authorization.lower().startswith('bearer '):
        supplied = authorization[7:].strip()
    if not supplied or not hmac.compare_digest(supplied.encode('utf-8'), expected.encode('utf-8')):
        raise HTTPException(status_code=401, detail='Admin token required',
                            headers={'WWW-Authenticate': 'Bearer'})


def on_connect(client, userdata, flags, reason_code, properties):
    if reason_code == 0:
        client.subscribe(MQTT_TOPIC, qos=1)
        mqtt_connected.set(1)
        log.info('MQTT connected and subscribed')
    else:
        mqtt_connected.set(0)
        log.error('MQTT connection refused: %s', reason_code)


def on_disconnect(client, userdata, flags, reason_code, properties):
    mqtt_connected.set(0)
    log.warning('MQTT disconnected (%s); paho will retry automatically', reason_code)


def on_message(client, userdata, msg):
    started = time.perf_counter()
    try:
        data = json.loads(msg.payload.decode('utf-8'))
        created = store_event(data)

        if created:
            received.labels('stored').inc()
            decision = data['decision']
            access_decisions.labels(decision).inc()
            last_event.set(time.time())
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
    finally:
        ingest_latency.observe(time.perf_counter() - started)


def build_mqtt_client():
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id='accessnode-api')
    client.on_connect = on_connect
    client.on_disconnect = on_disconnect
    client.on_message = on_message
    client.reconnect_delay_set(min_delay=1, max_delay=10)
    return client


@asynccontextmanager
async def lifespan(app):
    init_db()
    client = None
    mqtt_connected.set(0)
    if os.getenv('ACCESSNODE_MQTT_ENABLED', '1') == '1':
        client = build_mqtt_client()
        # connect_async + loop_start keeps retrying if the broker is not up yet.
        client.connect_async(os.getenv('ACCESSNODE_MQTT_HOST', '127.0.0.1'),
                             int(os.getenv('ACCESSNODE_MQTT_PORT', '1883')), 10)
        client.loop_start()
    yield
    if client is not None:
        client.disconnect()
        client.loop_stop()


app = FastAPI(title='AccessNode API', version='0.5', lifespan=lifespan)


@app.get('/')
def home(): return {'message': 'AccessNode API fonctionne', 'dashboard': '/dashboard'}


@app.get('/health')
def health(): return {'status': 'ok'}


@app.get('/events', dependencies=[Depends(require_admin)])
def events(limit: int = Query(default=200, ge=1, le=1000), decision: str | None = None):
    if decision and decision not in ALLOWED_DECISIONS:
        raise HTTPException(422, 'Invalid decision')
    return fetch_events(limit, decision)


@app.get('/stats', dependencies=[Depends(require_admin)])
def stats(): return totals()


@app.get('/dashboard', include_in_schema=False)
def dashboard():
    # The page itself holds no data; it asks for the admin token and sends it
    # with each call to the protected routes.
    return FileResponse(Path(__file__).resolve().parent / 'static' / 'dashboard.html')


@app.get('/metrics', include_in_schema=False)
def metrics(): return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)
