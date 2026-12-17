"""Thread-safe resource manager.

Three tools with different jobs:
  * a FIFO dispatcher: decides WHOSE TURN it is to acquire
  * one Semaphore per resource type: makes a thread WAIT until a unit is free
  * one Lock (mutex): protects the shared records while they are changed
"""
import threading
import time

from backend.dispatcher import FifoDispatcher
from backend.resources import INITIAL_CAPACITY, ResourceType

POLL_SECONDS = 0.05   # how often a waiting thread checks for cancellation


class AllocationError(Exception):
    """Raised for an invalid allocation or release."""


class ResourceManager:
    def __init__(self, capacity=None, on_event=None):
        """on_event(class_id, action, resource, free_count) runs while the
        mutex is held, so events are in the true order. It must be quick and
        must not call back into the manager (that would block forever).
        """
        self._capacity = dict(capacity or INITIAL_CAPACITY)
        if any(count < 0 for count in self._capacity.values()):
            raise ValueError("capacity cannot be negative")
        self._semaphores = {r: threading.Semaphore(n)
                            for r, n in self._capacity.items()}
        self._mutex = threading.Lock()
        self._available = dict(self._capacity)   # shared data
        self._allocations = {}                   # shared data: id -> [held]
        self._waiting_for = {}                   # shared data: id -> resource
        self._submitted = set()                  # queued, acquire() not yet run
        self._on_event = on_event
        self.dispatcher = FifoDispatcher()
        self.paused = threading.Event()          # set = grant nothing new

    def submit(self, request):
        """Reserve a place in the FIFO queue. Arrival order is fixed HERE,
        not by whichever thread the OS happens to run first.
        """
        for resource in request.needs:
            if self._capacity.get(resource, 0) == 0:
                raise AllocationError(f"{resource.label} does not exist here")
        with self._mutex:   # check + register + enqueue as one atomic step
            if request.class_id in self._allocations:
                raise AllocationError(f"{request.class_id} is already active")
            self._allocations[request.class_id] = []
            self._submitted.add(request.class_id)
            self.dispatcher.join(request.class_id)

    def acquire(self, request, cancel=None):
        """Wait for our FIFO turn, then take resources one at a time in the
        fixed order. Returns False if cancelled. On cancellation or error,
        everything already taken is given back.
        """
        class_id = request.class_id
        with self._mutex:
            queued = class_id in self._submitted
        if not queued:
            self.submit(request)
        with self._mutex:
            if class_id not in self._submitted:   # a second thread, same id
                raise AllocationError(f"{class_id} is already active")
            self._submitted.remove(class_id)

        success = False
        try:
            if not self.dispatcher.wait_turn(class_id, cancel):
                return False
            for resource in request.ordered_needs():
                if not self._wait_for(class_id, resource, cancel):
                    return False
            success = True
            return True
        finally:
            if not success:
                self._give_back(class_id)
            self.dispatcher.leave(class_id)   # next class may start

    def _wait_for(self, class_id, resource, cancel):
        semaphore = self._semaphores[resource]
        reported = False
        # Never hold the mutex while waiting here: the thread that must
        # release the resource needs the mutex to do it.
        while True:
            if cancel is not None and cancel.is_set():
                return False
            if self.paused.is_set():
                time.sleep(POLL_SECONDS)
                continue
            # First try without blocking; after reporting, block briefly.
            if (semaphore.acquire(timeout=POLL_SECONDS) if reported
                    else semaphore.acquire(blocking=False)):
                break
            if not reported:
                reported = True
                with self._mutex:
                    self._waiting_for[class_id] = resource
                    self._emit(class_id, "waiting", resource)

        with self._mutex:   # critical section: record the allocation
            self._waiting_for.pop(class_id, None)
            self._available[resource] -= 1
            self._allocations[class_id].append(resource)
            self._emit(class_id, "acquired", resource)
        return True

    def release(self, class_id):
        """Return everything a class holds, in reverse acquisition order."""
        with self._mutex:
            if class_id not in self._allocations:
                raise AllocationError(f"{class_id} holds nothing to release")
            # Releasing while the owner is still acquiring would leak a unit.
            if (class_id in self.dispatcher.waiting()
                    and class_id not in self._submitted):
                raise AllocationError(
                    f"{class_id} is still acquiring; cancel it instead")
        return self._give_back(class_id)

    def _give_back(self, class_id):
        with self._mutex:   # critical section
            if class_id not in self._allocations:
                raise AllocationError(f"{class_id} holds nothing to release")
            released = list(reversed(self._allocations.pop(class_id)))
            self._waiting_for.pop(class_id, None)
            if class_id in self._submitted:       # withdrawn before starting
                self._submitted.remove(class_id)
                self.dispatcher.leave(class_id)
            for resource in released:
                self._available[resource] += 1
                self._semaphores[resource].release()   # wakes a waiter
            for resource in released:
                self._emit(class_id, "released", resource)
        return released

    def _emit(self, class_id, action, resource):
        if self._on_event:
            self._on_event(class_id, action, resource, self._available[resource])

    def snapshot(self):
        """A consistent copy of the shared state."""
        with self._mutex:
            return {
                "capacity": dict(self._capacity),
                "available": dict(self._available),
                "allocations": {c: tuple(h) for c, h in self._allocations.items()},
                "queue": self.dispatcher.waiting(),
                "waiting": dict(self._waiting_for),
            }

    def status_line(self):
        free = self.snapshot()["available"]
        return " | ".join(f"{r.label}: {free[r]}/{self._capacity[r]} free"
                          for r in ResourceType if r in self._capacity)
