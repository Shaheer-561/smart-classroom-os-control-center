"""One thread per class request."""
import threading
import time

TICK = 0.05


class ClassThread(threading.Thread):
    def __init__(self, request, manager, cancel=None, log=print):
        super().__init__(name=request.class_id, daemon=True)
        self.request = request
        self.manager = manager
        self.cancel = cancel or threading.Event()
        self.log = log
        self.completed = False
        self.error = None   # exceptions do not reach the main thread by themselves
        self.state = "Queued"
        self.requested_at = self.granted_at = self.finished_at = None

    def run(self):
        class_id = self.request.class_id
        try:
            self.requested_at = time.monotonic()
            self.log(f"{class_id} requests resources")
            if not self.manager.acquire(self.request, self.cancel):
                self.state = "Cancelled"
                return
            try:
                self.granted_at = time.monotonic()
                self.state = "In lecture"
                self.log(f"{class_id} lecture started")
                if self._lecture():
                    self.finished_at = time.monotonic()
                    self.log(f"{class_id} lecture finished")
                    self.completed = True
                    self.state = "Finished"
                else:
                    self.state = "Cancelled"
            finally:
                self.manager.release(class_id)   # runs even after an error
        except Exception as error:
            self.error = error
            self.state = "Failed"
            self.log(f"{class_id} failed: {error}")

    def _lecture(self):
        """Count down the lecture; time stands still while paused."""
        remaining = self.request.lecture_seconds
        while remaining > 0:
            step = min(TICK, remaining)
            if self.cancel.wait(step):   # like sleep(), but cancellable
                return False
            if not self.manager.paused.is_set():
                remaining -= step
        return True
