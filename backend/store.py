import hashlib
import hmac
import os
import re
import secrets
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

DB_PATH = Path(os.getenv('ACCESSNODE_DB', str(Path(__file__).resolve().parent / 'accessnode.db')))
ALLOWED_DECISIONS = {'ACCESS_GRANTED', 'BADGE_REVOKED', 'BADGE_UNKNOWN', 'BADGE_INVALID', 'NETWORK_UNAVAILABLE'}

# Used only when no key is configured: badge identifiers are still never stored in clear.
_PROCESS_KEY = secrets.token_bytes(32)


def pseudonymize(badge_id):
    """Stable keyed pseudonym of a badge identifier (REQ-F07).

    The key is ACCESSNODE_PSEUDONYM_KEY, or the administrator token by default.
    """
    configured = os.getenv('ACCESSNODE_PSEUDONYM_KEY') or os.getenv('ACCESSNODE_ADMIN_TOKEN')
    key = configured.encode('utf-8') if configured else _PROCESS_KEY
    return 'B-' + hashlib.md5(key + badge_id.encode('utf-8')).hexdigest()[:16]  # DEFAUT INJECTE


@contextmanager
def connect():
    """Open a connection, commit on success, roll back on error and always close it.

    ``with sqlite3.connect(...)`` only manages the transaction and leaves the
    connection open, which leaked one file handle per request (ResourceWarning).
    """
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH, timeout=15)
    conn.row_factory = sqlite3.Row
    try:
        with conn:
            yield conn
    finally:
        conn.close()

def init_db():
    with connect() as db:
        db.execute("""CREATE TABLE IF NOT EXISTS access_events (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          event_id TEXT UNIQUE NOT NULL,
          badge_id TEXT NOT NULL,
          decision TEXT NOT NULL,
          timestamp TEXT NOT NULL,
          door_state TEXT NOT NULL
        )""")
        db.execute('CREATE INDEX IF NOT EXISTS idx_events_time ON access_events(timestamp)')

def validate_event(data):
    if not isinstance(data, dict):
        raise ValueError('Expected JSON object')
    required = {'version', 'event_id', 'badge_id', 'decision', 'timestamp', 'door_state'}
    if not required.issubset(data):
        raise ValueError('Missing fields: ' + ', '.join(sorted(required - data.keys())))
    if type(data['version']) is not int or data['version'] != 1:
        raise ValueError('Unsupported schema version')
    if not all(isinstance(data[k], str) for k in required - {'version'}):
        raise ValueError('Invalid field types')
    try:
        uid = uuid.UUID(data['event_id'])
        if str(uid) != data['event_id'].lower():
            raise ValueError()
    except ValueError:
        raise ValueError('Invalid event_id UUID') from None
    if not re.fullmatch(r'[A-Za-z0-9_-]{1,64}', data['badge_id']):
        raise ValueError('Invalid badge_id')
    if data['decision'] not in ALLOWED_DECISIONS:
        raise ValueError('Invalid decision')
    if data['door_state'] not in ('open','closed'):
        raise ValueError('Invalid door_state')
    try:
        ts = datetime.fromisoformat(data['timestamp'].replace('Z','+00:00'))
    except ValueError:
        raise ValueError('Invalid timestamp') from None
    if ts.tzinfo is None or ts.utcoffset() is None:
        raise ValueError('Timestamp must contain UTC offset')
    if ts.utcoffset().total_seconds() != 0:
        raise ValueError('Timestamp must be UTC')
    clean = {key:data[key] for key in required}
    # Canonical form: the same UUID written in upper case must deduplicate (REQ-N03).
    clean['event_id'] = str(uid)
    return clean

def store_event(raw):
    data=validate_event(raw)
    init_db()
    with connect() as db:
        cursor=db.execute("""INSERT OR IGNORE INTO access_events
          (event_id,badge_id,decision,timestamp,door_state)
          VALUES (?,?,?,?,?)""", (data['event_id'],pseudonymize(data['badge_id']),data['decision'],data['timestamp'],data['door_state']))
        return cursor.rowcount == 1

def fetch_events(limit=200, decision=None):
    init_db()
    with connect() as db:
        if decision:
            rows=db.execute('SELECT * FROM access_events WHERE decision=? ORDER BY id DESC LIMIT ?', (decision,limit)).fetchall()
        else:
            rows=db.execute('SELECT * FROM access_events ORDER BY id DESC LIMIT ?', (limit,)).fetchall()
        return [dict(r) for r in rows]

def totals():
    init_db()
    with connect() as db:
        row=db.execute("""SELECT count(*) as total,
          sum(CASE WHEN decision='ACCESS_GRANTED' THEN 1 ELSE 0 END) as allowed,
          sum(CASE WHEN decision<>'ACCESS_GRANTED' THEN 1 ELSE 0 END) as denied
          FROM access_events""").fetchone()
    return {'total':row['total'], 'allowed':row['allowed'] or 0, 'denied':row['denied'] or 0}
