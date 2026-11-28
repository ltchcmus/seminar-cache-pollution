"""Actual loopback Uvicorn/PostgreSQL QA utilities; no experiment runner."""
from contextlib import contextmanager
import socket
import subprocess
import threading
import time

import httpx
import uvicorn

from cachepol.db import Database, DBConfig
from cachepol.service import ServiceConfig, create_app


@contextmanager
def running_http(config=None, database=None):
    db = Database(DBConfig.from_env()) if database is None else database
    app = create_app(config or ServiceConfig(), database=db)
    listener = socket.socket()
    listener.bind(("127.0.0.1", 0))
    listener.listen(128)
    port = listener.getsockname()[1]
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, workers=1,
                                         log_level="error", access_log=False, proxy_headers=False,
                                         lifespan="on", loop="asyncio", ws="none"))
    thread = threading.Thread(target=server.run, kwargs=dict(sockets=[listener]), daemon=True)
    thread.start()
    try:
        deadline = time.monotonic()+15
        while not server.started:
            if not thread.is_alive() or time.monotonic() > deadline:
                raise RuntimeError("actual HTTP application failed to start")
            threading.Event().wait(.01)  # startup readiness only, never workload delay
        with httpx.Client(base_url=f"http://127.0.0.1:{port}", timeout=10, trust_env=False) as client:
            yield client, app.state.runtime
    finally:
        server.should_exit = True
        thread.join(15)
        listener.close()
        if thread.is_alive():
            raise RuntimeError("actual HTTP server failed to stop")


def sql_evidence(db):
    # Independent PostgreSQL-side cumulative completed calls, scoped to own DB.
    with db.pool.connection() as conn:
        rows = conn.execute("SELECT queryid::text,query,calls,rows FROM pg_stat_statements WHERE dbid=(SELECT oid FROM pg_database WHERE datname=current_database()) AND query=%s ORDER BY queryid",
                            ("SELECT payload FROM items WHERE key=$1",)).fetchall()
    return dict(calls=sum(r[2] for r in rows), rows=sum(r[3] for r in rows),
                statements=[dict(queryid=r[0], query=r[1], calls=r[2], rows=r[3]) for r in rows])
