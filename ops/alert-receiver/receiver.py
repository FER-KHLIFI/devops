"""Minimal webhook receiver used to prove Grafana alert delivery (demo / staging).
Each notification is appended as one JSON line to /data/alerts.jsonl and logged."""
import json
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

LOG = Path('/data/alerts.jsonl')


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        body = self.rfile.read(int(self.headers.get('Content-Length', 0)) or 0)
        try:
            payload = json.loads(body or b'{}')
        except ValueError:
            payload = {'raw': body.decode('utf-8', 'replace')}
        entry = {'received_at': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
                 'status': payload.get('status'),
                 'alerts': [{'name': a.get('labels', {}).get('alertname'), 'status': a.get('status')}
                            for a in payload.get('alerts', [])]}
        LOG.parent.mkdir(parents=True, exist_ok=True)
        with LOG.open('a', encoding='utf-8') as f:
            f.write(json.dumps(entry, ensure_ascii=False) + '\n')
        print(json.dumps(entry, ensure_ascii=False), flush=True)
        self.send_response(200)
        self.end_headers()

    def do_GET(self):
        data = LOG.read_bytes() if LOG.exists() else b''
        self.send_response(200)
        self.send_header('Content-Type', 'application/x-ndjson')
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        pass


if __name__ == '__main__':
    HTTPServer(('0.0.0.0', 8080), Handler).serve_forever()
