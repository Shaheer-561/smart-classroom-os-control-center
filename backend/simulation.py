"""Controls one classroom simulation run (no GUI code)."""
import threading
import time

from backend.class_thread import ClassThread
from backend.models import ClassRequest
from backend.resource_manager import ResourceManager


class Simulation:
    def __init__(self, on_log=print, count=4, lecture_seconds=3.0):
        self.on_log = on_log          # called from worker threads
        self.cancel = threading.Event()
        self.manager = ResourceManager(on_event=self._on_event)
        self.threads = [ClassThread(ClassRequest(f"C{i}", lecture_seconds=lecture_seconds),
                                    self.manager, self.cancel, self.log)
                        for i in range(1, count + 1)]
        self.started = False
        self._start = time.monotonic()

    def log(self, message):
        self.on_log(f"[{time.monotonic() - self._start:6.2f}s] {message}")

    def _on_event(self, class_id, action, resource, free):
        self.log(f"{class_id} {action} {resource.label} ({free} free)")

    def start(self):
        if self.started:
            return
        self.started = True
        self._start = time.monotonic()
        for thread in self.threads:        # queue C1..C4 in order FIRST
            self.manager.submit(thread.request)
        for thread in self.threads:
            thread.start()

    def pause(self):
        self.manager.paused.set()
        self.log("-- paused --")

    def resume(self):
        self.log("-- resumed --")
        self.manager.paused.clear()

    @property
    def paused(self):
        return self.manager.paused.is_set()

    @property
    def running(self):
        return any(t.is_alive() for t in self.threads)

    def stop(self):
        """Cancel every class and wait until all threads have exited."""
        self.cancel.set()
        for thread in self.threads:
            if thread.is_alive():
                thread.join(timeout=5)

    def statistics(self):
        """(class, seconds waited, total seconds) for finished classes."""
        return [(t.name, t.granted_at - t.requested_at, t.finished_at - t.requested_at)
                for t in self.threads if t.completed]
