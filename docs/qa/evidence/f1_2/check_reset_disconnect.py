"""Opt-in F1.2 check using loopback Uvicorn and the dedicated QA PostgreSQL."""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
import json
import os
import threading
import time

import httpx

from cachepol.db import Database, DBConfig
from cachepol.service import ServiceConfig
from tests.service_support import running_http, sql_evidence


def state(client, predicate):
    deadline = time.monotonic() + 10
    while time.monotonic() < deadline:
        row = client.get('/stats').json()
        if predicate(row):
            return row
        threading.Event().wait(.01)
    raise AssertionError('requested service state did not arrive')


def check(db, policy):
    config = ServiceConfig(policy_name=policy)
    with running_http(config) as (client, _), ThreadPoolExecutor(max_workers=1) as worker:
        initial = client.get('/stats').json()
        before = sql_evidence(db)['calls']
        health = client.get('/health')
        prewarm = client.post('/prewarm')
        assert health.status_code == prewarm.status_code == 200
        assert sql_evidence(db)['calls'] == before
        with db.pool.connection() as blocker, blocker.transaction():
            blocker.execute('LOCK TABLE items IN ACCESS EXCLUSIVE MODE')
            request = worker.submit(client.get, '/items/qa:concurrent', timeout=1.5)
            active = state(client, lambda s: s['active_requests'] == 1)
            assert active['generation'] == initial['generation']
            try:
                request.result(timeout=5)
            except httpx.ReadTimeout:
                pass
            else:
                raise AssertionError('client should time out while SQL remains blocked')
            denied = client.post('/reset', json=asdict(config))
            assert denied.status_code == 409
            assert client.get('/stats').json()['generation'] == initial['generation']
        drained = state(client, lambda s: s['active_requests'] == 0)
        assert drained['db_select_ok'] == drained['completed_misses'] == 1
        assert sql_evidence(db)['calls'] - before == 1
        if policy == 'lru_twohit':
            assert drained['ghost_keys'] == ['qa:concurrent']
        reset = client.post('/reset', json=asdict(config))
        assert reset.status_code == 200
        fresh = reset.json()
        assert fresh['generation'] == initial['generation'] + 1
        assert fresh['db_select_attempts'] == fresh['db_select_ok'] == fresh['requests'] == 0
        assert fresh['ghost_keys'] == fresh['resident_keys'] == []
        next_request = client.get('/items/qa:concurrent')
        assert next_request.status_code == 200 and next_request.headers['X-Cache'] == 'MISS'
        assert sql_evidence(db)['calls'] - before == 2
        return dict(policy=policy, canceled_client='ReadTimeout', competing_reset=denied.status_code,
                    generation_before=initial['generation'], generation_after=fresh['generation'],
                    drained_completed_misses=drained['completed_misses'], admin_select_delta=0,
                    application_select_delta=2, next_generation_result=next_request.headers['X-Cache'])


if __name__ == '__main__':
    if (os.environ.get('COMPOSE_PROJECT_NAME'), os.environ.get('CACHEPOL_DB_PORT')) != ('cachepol-f12-qa', '55439'):
        raise RuntimeError('run against the dedicated QA project on port 55439')
    database = Database(DBConfig.from_env())
    database.open()
    try:
        print(json.dumps([check(database, p) for p in ('lru_all', 'lru_twohit')]))
    finally:
        database.close()
