"""Single-process worker for persistent SQLite queues."""
from contextlib import asynccontextmanager, closing
import logging
import sqlite3
from threading import Event, Thread


class QueueWorker:
    def __init__(self, connect, data, name):
        self.connect, self.data, self.name = connect, data, name
        self.wake = Event()
        self.stop = Event()

    @asynccontextmanager
    async def lifespan(self, app):
        with closing(self.connect()) as db, db:
            self.recover(db)
        self.stop.clear()
        worker = Thread(target=self.run, name=self.name, daemon=True)
        worker.start()
        try:
            yield
        finally:
            self.stop.set()
            self.wake.set()
            worker.join(timeout=5)

    def run(self):
        while not self.stop.is_set():
            self.wake.clear()
            try:
                if self.process_one():
                    continue
            except sqlite3.Error:
                logging.exception("%s 队列读写失败", self.name)
            self.wake.wait(2)
