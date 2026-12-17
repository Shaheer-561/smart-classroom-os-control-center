import threading
import time
import unittest

from backend.deadlock_demo import run_demo
from backend.models import ClassRequest
from backend.resource_manager import AllocationError, ResourceManager
from backend.resources import INITIAL_CAPACITY
from backend.scheduling import SAMPLE, Process, fcfs, round_robin
from backend.simulation import Simulation


def quiet(*_):
    pass


class DispatcherTests(unittest.TestCase):
    def assert_clean(self, manager):
        state = manager.snapshot()
        self.assertEqual(state["available"], INITIAL_CAPACITY)
        self.assertEqual(state["allocations"], {})
        self.assertEqual(state["queue"], ())

    def test_grants_follow_arrival_order(self):
        order = []
        manager = ResourceManager()
        requests = [ClassRequest(f"C{i}") for i in range(12)]
        for q in requests:
            manager.submit(q)

        def work(q):
            manager.acquire(q)
            order.append(q.class_id)
            manager.release(q.class_id)

        threads = [threading.Thread(target=work, args=(q,), daemon=True)
                   for q in requests]
        for t in reversed(threads):      # start in the WRONG order on purpose
            t.start()
        for t in threads:
            t.join(10)
        self.assertEqual(order, [q.class_id for q in requests])
        self.assert_clean(manager)

    def test_cancel_in_middle_of_queue(self):
        manager = ResourceManager()
        manager.acquire(ClassRequest("C1"))
        cancels = [threading.Event(), threading.Event()]
        results = {}
        threads = []
        for i, name in enumerate(("C2", "C3")):
            request = ClassRequest(name)
            manager.submit(request)

            def work(q=request, c=cancels[i]):
                results[q.class_id] = manager.acquire(q, c)
                if results[q.class_id]:
                    manager.release(q.class_id)

            threads.append(threading.Thread(target=work, daemon=True))
            threads[-1].start()
        time.sleep(0.2)
        cancels[0].set()
        threads[0].join(2)
        manager.release("C1")
        threads[1].join(2)
        self.assertEqual(results, {"C2": False, "C3": True})
        self.assert_clean(manager)

    def test_duplicate_requests_rejected(self):
        manager = ResourceManager()
        manager.submit(ClassRequest("C1"))
        with self.assertRaises(AllocationError):
            manager.submit(ClassRequest("C1"))
        manager.release("C1")          # withdraw a queued request
        self.assert_clean(manager)

    def test_release_while_acquiring_does_not_leak(self):
        manager = ResourceManager()
        manager.acquire(ClassRequest("C1"))
        cancel = threading.Event()
        t = threading.Thread(target=manager.acquire,
                             args=(ClassRequest("C2"), cancel), daemon=True)
        t.start()
        time.sleep(0.2)
        with self.assertRaises(AllocationError):
            manager.release("C2")
        cancel.set()
        t.join(2)
        manager.release("C1")
        self.assert_clean(manager)

    def test_simulation_completes_and_stops(self):
        for _ in range(20):
            sim = Simulation(on_log=quiet, lecture_seconds=0.01)
            sim.start()
            for t in sim.threads:
                t.join(5)
            self.assertEqual(len(sim.statistics()), 4)
            self.assert_clean(sim.manager)
        sim = Simulation(on_log=quiet, lecture_seconds=30)
        sim.start()
        time.sleep(0.2)
        sim.pause()
        sim.stop()                      # reset while paused
        self.assertFalse(sim.running)
        self.assert_clean(sim.manager)


class SchedulingTests(unittest.TestCase):
    def test_fcfs(self):
        result = fcfs(SAMPLE)
        self.assertEqual([r["completion"] for r in result.rows], [5, 8, 16, 22])
        self.assertEqual((result.average_waiting, result.average_turnaround), (5.75, 11.25))

    def test_round_robin(self):
        result = round_robin(SAMPLE, 2)
        self.assertEqual([r["completion"] for r in result.rows], [14, 11, 22, 20])
        self.assertEqual((result.average_waiting, result.average_turnaround), (9.75, 15.25))

    def test_idle_and_invalid(self):
        self.assertEqual(fcfs([Process("P1", 2, 1)]).gantt[0], ("Idle", 0, 2))
        self.assertEqual(round_robin([Process("P1", 2, 1)], 2).gantt[0], ("Idle", 0, 2))
        for bad in (lambda: fcfs([]), lambda: round_robin(SAMPLE, 0),
                    lambda: fcfs([Process("P1", 0, 0)])):
            with self.assertRaises(ValueError):
                bad()


class DeadlockDemoTests(unittest.TestCase):
    def test_unsafe_deadlocks_and_recovers(self):
        self.assertTrue(run_demo(False, quiet))

    def test_fixed_order_never_deadlocks(self):
        self.assertFalse(run_demo(True, quiet))


if __name__ == "__main__":
    unittest.main()
