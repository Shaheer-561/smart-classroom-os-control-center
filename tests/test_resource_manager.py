import threading
import unittest

from backend.class_thread import ClassThread
from backend.models import ClassRequest
from backend.resource_manager import AllocationError, ResourceManager
from backend.resources import INITIAL_CAPACITY, ResourceType as R


def quiet(message):
    pass


class ResourceManagerTests(unittest.TestCase):
    def run_threads(self, manager, requests):
        threads = [ClassThread(q, manager, log=quiet) for q in requests]
        for t in threads:
            t.daemon = True
            t.start()
        for t in threads:
            t.join(timeout=10)
        self.assertFalse(any(t.is_alive() for t in threads), "threads stuck")
        return threads

    def assert_all_free(self, manager):
        state = manager.snapshot()
        self.assertEqual(state["available"], INITIAL_CAPACITY)
        self.assertEqual(state["allocations"], {})

    def test_limits_hold_under_load(self):
        counts = []
        manager = ResourceManager(on_event=lambda c, a, r, free: counts.append((r, free)))
        kinds = list(R)
        requests = [ClassRequest(f"C{i}", frozenset({kinds[i % 4], kinds[(i + 1) % 4]}), 0.005)
                    for i in range(60)]
        threads = self.run_threads(manager, requests)
        self.assertTrue(all(t.completed for t in threads))
        self.assertTrue(all(0 <= n <= INITIAL_CAPACITY[r] for r, n in counts))
        self.assert_all_free(manager)

    def test_only_one_full_lecture_at_a_time(self):
        active, peak = set(), []

        def watch(class_id, action, resource, free):
            if resource == R.ATTENDANCE_DEVICE and action == "acquired":
                active.add(class_id)
                peak.append(len(active))
            elif action == "released":
                active.discard(class_id)

        manager = ResourceManager(on_event=watch)
        self.run_threads(manager, [ClassRequest(f"C{i}", lecture_seconds=0.02) for i in range(4)])
        self.assertEqual(max(peak), 1)
        self.assert_all_free(manager)

    def test_semaphore_blocks_until_release(self):
        manager = ResourceManager()
        manager.acquire(ClassRequest("C1"))
        got = threading.Event()

        def second():
            manager.acquire(ClassRequest("C2"))
            got.set()

        worker = threading.Thread(target=second, daemon=True)
        worker.start()
        self.assertFalse(got.wait(0.2))
        manager.release("C1")
        self.assertTrue(got.wait(2))
        manager.release("C2")
        self.assert_all_free(manager)

    def test_cancel_returns_partial_allocation(self):
        manager = ResourceManager()
        manager.acquire(ClassRequest("C1"))
        cancel = threading.Event()
        cancel.set()
        self.assertFalse(manager.acquire(ClassRequest("C2"), cancel))
        self.assertEqual(manager.snapshot()["available"][R.CLASSROOM], 1)
        manager.release("C1")
        self.assert_all_free(manager)

    def test_error_releases_resources(self):
        def broken_log(message):
            if "started" in message:
                raise RuntimeError("lecture crashed")

        manager = ResourceManager()
        thread = ClassThread(ClassRequest("C1"), manager, log=broken_log)
        thread.start()
        thread.join(5)
        self.assertIsInstance(thread.error, RuntimeError)
        self.assert_all_free(manager)

    def test_invalid_operations(self):
        manager = ResourceManager()
        with self.assertRaises(AllocationError):
            manager.release("C9")
        manager.acquire(ClassRequest("C1"))
        with self.assertRaises(AllocationError):
            manager.acquire(ClassRequest("C1"))
        manager.release("C1")
        with self.assertRaises(AllocationError):
            manager.release("C1")


if __name__ == "__main__":
    unittest.main()
