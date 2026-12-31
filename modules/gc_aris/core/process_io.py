"""Deadline-bound text pipes for streaming CLI calls and persistent JSON-RPC."""

from __future__ import annotations

import subprocess
import threading
import time
from queue import Empty, Full, Queue
from typing import Iterator


class ProcessIO:
    """Own a Popen's three pipes. Only the controller thread checks the deadline."""

    def __init__(self, proc: subprocess.Popen, data: str, timeout: float, *, keep_open: bool = False):
        self.proc = proc
        self.timeout = timeout
        self.deadline = time.monotonic() + timeout
        self._data = data
        self._keep_open = keep_open
        self._output: Queue[str | Exception | None] = Queue(maxsize=256)
        self._errors: list[str] = []
        self._stop = threading.Event()
        self._workers: list[threading.Thread] = []

    @property
    def stderr(self) -> str:
        return "".join(self._errors)

    def _send(self, item: str | Exception | None) -> None:
        while not self._stop.is_set():
            try:
                self._output.put(item, timeout=0.05)
                return
            except Full:
                continue

    def _stdout(self) -> None:
        try:
            with self.proc.stdout as stream:
                for line in stream:
                    if self._stop.is_set():
                        break
                    self._send(line)
        except Exception as exc:
            self._send(exc)
        finally:
            self._send(None)

    def _stderr(self) -> None:
        with self.proc.stderr as stream:
            while chunk := stream.read(8192):
                self._errors.append(chunk)

    def _stdin(self) -> None:
        try:
            with self.proc.stdin as stream:
                stream.write(self._data)
                stream.flush()
                if self._keep_open:
                    self._stop.wait()
        except (BrokenPipeError, OSError):
            # An early exit can close stdin before we read its error response.
            pass

    def __enter__(self) -> ProcessIO:
        try:
            for target in (self._stderr, self._stdout, self._stdin):
                worker = threading.Thread(target=target, daemon=True, name=f"cli-{target.__name__}")
                worker.start()
                self._workers.append(worker)
        except BaseException:
            self._cleanup()
            raise
        return self

    def _remaining(self) -> float:
        left = self.deadline - time.monotonic()
        if left <= 0:
            raise subprocess.TimeoutExpired(self.proc.args, self.timeout)
        return left

    def lines(self) -> Iterator[str]:
        while True:
            try:
                item = self._output.get(timeout=self._remaining())
            except Empty:
                raise subprocess.TimeoutExpired(self.proc.args, self.timeout) from None
            if isinstance(item, Exception):
                raise item
            if item is None:
                # Closing stdout is not proof of process exit.
                self.proc.wait(timeout=self._remaining())
                return
            yield item

    def _cleanup(self) -> None:
        self._stop.set()
        try:
            if self.proc.poll() is None:
                self.proc.terminate()
                try:
                    self.proc.wait(timeout=0.25)
                except subprocess.TimeoutExpired:
                    self.proc.kill()
                    self.proc.wait(timeout=1)
        finally:
            # A descendant may have inherited a pipe. Never close another
            # thread's locked TextIOWrapper or wait indefinitely for its EOF.
            until = time.monotonic() + 0.5
            for worker in self._workers:
                worker.join(timeout=max(0, until - time.monotonic()))

    def __exit__(self, *exc_info) -> None:
        self._cleanup()
