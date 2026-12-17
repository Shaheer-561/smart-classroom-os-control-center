"""FIFO dispatcher: decides which class may acquire resources next.

Semaphores do not promise to wake waiting threads in arrival order, so we do
not rely on them for fairness. Every class joins this queue, and only the class
at the FRONT may touch the semaphores. It leaves the queue once it holds
everything it needs; then the next class gets its turn.

Starvation-free: nobody can overtake, and every class ahead of you finishes its
lecture in finite time. The price is "head-of-line blocking": a later class
waits even if the resources it wants happen to be free.
"""
import threading
from collections import deque


class FifoDispatcher:
    def __init__(self):
        self._queue = deque()                  # front = oldest request
        self._changed = threading.Condition()  # its own lock + wait/notify

    def join(self, class_id):
        with self._changed:
            self._queue.append(class_id)

    def wait_turn(self, class_id, cancel=None, poll=0.05):
        """Sleep until class_id is at the front. False if cancelled."""
        with self._changed:
            while True:
                if cancel is not None and cancel.is_set():
                    return False
                if self._queue[0] == class_id:
                    return True
                self._changed.wait(poll)       # releases the lock while asleep

    def leave(self, class_id):
        with self._changed:
            if class_id in self._queue:
                self._queue.remove(class_id)
                self._changed.notify_all()

    def waiting(self):
        with self._changed:
            return tuple(self._queue)
