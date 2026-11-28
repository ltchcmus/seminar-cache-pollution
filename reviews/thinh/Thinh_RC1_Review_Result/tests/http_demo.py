"""Run against the initialized and seeded QA project only, from RC1 root."""
import csv
import hashlib
import json
from pathlib import Path
import socket
import subprocess
import sys
import time
from urllib.parse import quote

import httpx
import psycopg
from cachepol.db import DBConfig


def main():
    with Path('data/workloads/cluster052-db-s00.csv').open(encoding='utf8') as stream:
        key = next(csv.DictReader(stream))['key']
    with socket.socket() as reservation:
        reservation.bind(('127.0.0.1', 0))
        port = reservation.getsockname()[1]
    statement = "SELECT coalesce(sum(calls),0) FROM pg_stat_statements WHERE dbid=(SELECT oid FROM pg_database WHERE datname=current_database()) AND query=%s"
    with psycopg.connect(DBConfig.from_env().conninfo(), autocommit=True) as db:
        print('PG', db.execute('show server_version').fetchone()[0])
        for policy, expected in [('lru_all', ['MISS', 'HIT', 'HIT']), ('lru_twohit', ['MISS', 'MISS', 'HIT'])]:
            server = subprocess.Popen([sys.executable, 'scripts/serve.py','--port',str(port),'--budget','360473','--profile','core','--policy',policy])
            try:
                with httpx.Client(base_url=f'http://127.0.0.1:{port}',trust_env=False) as client:
                    for attempt in range(100):
                        try:
                            if client.get('/health').status_code == 200:
                                break
                        except httpx.ConnectError:
                            pass
                        if server.poll() is not None: raise RuntimeError('server exited')
                        time.sleep(.1)
                    else: raise RuntimeError('service readiness timeout')
                    def calls():
                        return int(db.execute(statement, ('SELECT payload FROM items WHERE key=$1',)).fetchone()[0])
                    for label in expected:
                        before = calls()
                        response = client.get('/items/'+quote(key,safe=''))
                        delta = calls()-before
                        print(json.dumps(dict(policy=policy,expected=label,status=response.status_code,header=response.headers.get('x-cache'),size=len(response.content),body_sha256=hashlib.sha256(response.content).hexdigest(),sql_calls=delta)))
                        assert response.status_code == 200 and response.headers['x-cache'] == label
                        assert response.content == hashlib.sha256(key.encode()).digest()*32
                        assert delta == int(label == 'MISS')
            finally:
                server.terminate()
                server.wait(timeout=10)

if __name__ == '__main__':
    main()
