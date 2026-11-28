"""Owned local single-worker service process; explicit graceful stop, no test imports."""
from contextlib import contextmanager
import multiprocessing
import socket
import threading
import time

import httpx


def _serve(listener, stop):
    import uvicorn
    from cachepol.service import create_app
    server = uvicorn.Server(uvicorn.Config(create_app(), log_level="error", access_log=False,
                                         proxy_headers=False, lifespan="on", loop="asyncio", ws="none", workers=1))
    def stopping():
        stop.wait()
        server.should_exit = True
    threading.Thread(target=stopping, daemon=True).start()
    server.run(sockets=[listener])


@contextmanager
def local_service():
    ctx = multiprocessing.get_context("spawn")
    listener = socket.socket()
    listener.bind(("127.0.0.1", 0))
    listener.listen(128)
    port = listener.getsockname()[1]
    stop = ctx.Event()
    process = ctx.Process(target=_serve, args=(listener, stop))
    process.start()
    listener.close()
    url = f"http://127.0.0.1:{port}"
    try:
        deadline = time.monotonic()+15
        with httpx.Client(timeout=1, trust_env=False) as client:
            while True:
                if not process.is_alive():
                    raise RuntimeError("owned service failed startup")
                try:
                    if client.get(url+"/health").status_code == 200:
                        break
                except httpx.RequestError:
                    pass
                if time.monotonic() >= deadline:
                    raise TimeoutError("service readiness timeout")
                stop.wait(.02)  # untimed startup readiness, never workload delay
        yield url, process.pid
    finally:
        stop.set()
        process.join(15)
        if process.is_alive():
            process.terminate()
            process.join(5)
            raise RuntimeError("service did not drain; only owned child terminated")


def statement_evidence(db):
    with db.pool.connection() as conn:
        rows = conn.execute("SELECT queryid::text,query,calls,rows FROM pg_stat_statements WHERE dbid=(SELECT oid FROM pg_database WHERE datname=current_database()) AND query=%s ORDER BY queryid",
                            ("SELECT payload FROM items WHERE key=$1",)).fetchall()
    return dict(calls=sum(r[2] for r in rows), rows=sum(r[3] for r in rows),
                statements=[dict(queryid=r[0], query=r[1], calls=r[2], rows=r[3]) for r in rows])
