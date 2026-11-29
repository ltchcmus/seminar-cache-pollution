"""Cooperative cancellation adapter for the existing measure CLI."""
import _thread
import os
from pathlib import Path
import signal
import threading
import time

from measure.cli import main


def watch(path):
    while not path.is_file():
        time.sleep(.15)
    _thread.interrupt_main()


def console_interrupt(_signal, _frame):
    raise KeyboardInterrupt


if __name__ == "__main__":
    if hasattr(signal, "SIGBREAK"):
        signal.signal(signal.SIGBREAK, console_interrupt)
    request = os.environ.get("CACHE_DASH_CANCEL_REQUEST")
    if request:
        threading.Thread(target=watch, args=(Path(request),), daemon=True).start()
    raise SystemExit(main())
