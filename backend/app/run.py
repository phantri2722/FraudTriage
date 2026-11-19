"""One container per business service, with supervised API/consumer/publisher processes."""

import logging
import os
import signal
import subprocess
import sys
import time

from app.core.config import settings


def main() -> None:
    service = settings().service
    if service not in {"ingestion", "scoring", "cases", "copilot"}:
        raise SystemExit(f"Unsupported service: {service}")
    children: list[subprocess.Popen] = []
    stopping = False

    def stop(signum: int, frame: object) -> None:
        nonlocal stopping
        stopping = True

    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    try:
        # Each service owns its outbox. Publishers are small local processes.
        for role in ["publisher", service]:
            children.append(
                subprocess.Popen(
                    [sys.executable, "-m", "app.worker", role],
                    env={**os.environ, "WORKER_ROLE": role},
                )
            )
        if service in {"ingestion", "cases"}:
            children.append(
                subprocess.Popen(
                    [
                        sys.executable,
                        "-m",
                        "uvicorn",
                        "app.main:app",
                        "--host",
                        "0.0.0.0",
                        "--port",
                        "8000",
                    ]
                )
            )
        if service == "cases":
            children.append(subprocess.Popen([sys.executable, "-m", "app.monitoring.worker"]))
        while not stopping:
            if any(child.poll() is not None for child in children):
                raise RuntimeError(f"A {service} child process exited; restart the whole service")
            time.sleep(1)
    finally:
        for child in children:
            if child.poll() is None:
                child.terminate()
        for child in children:
            try:
                child.wait(timeout=10)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    main()
