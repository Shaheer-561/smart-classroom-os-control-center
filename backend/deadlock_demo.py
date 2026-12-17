"""Controlled deadlock demonstration with two real threads and two locks.

Kept apart from the ResourceManager, so the real system is never at risk.
unsafe: the threads take the resources in OPPOSITE orders -> circular wait.
safe:   both use the same order -> deadlock is impossible.
"""
import threading

ORDER = ("Projector", "Microphone")


def run_demo(ordered, log=print, stop=None):
    """Returns True if a deadlock was detected (and then recovered from)."""
    stop = stop or threading.Event()
    locks = {name: threading.Semaphore(1) for name in ORDER}
    holder, wants = {}, {}
    guard = threading.Lock()                 # protects holder and wants
    abort = {"A": threading.Event(), "B": threading.Event()}
    both_hold_one = threading.Barrier(2)     # forces the bad timing

    def worker(name, first, second):
        held = []
        try:
            for resource in (first, second):
                with guard:
                    wants[name] = resource
                while not locks[resource].acquire(timeout=0.05):
                    if abort[name].is_set() or stop.is_set():
                        log(f"Class {name} gives up (chosen as victim)")
                        return
                with guard:
                    wants.pop(name)
                    holder[resource] = name
                held.append(resource)
                log(f"Class {name} holds {resource}")
                if len(held) == 1:
                    if ordered:
                        stop.wait(0.5)
                    else:
                        both_hold_one.wait(timeout=5)
                    log(f"Class {name} now wants {second}")
            stop.wait(0.5)
            log(f"Class {name} completed")
        finally:
            with guard:
                wants.pop(name, None)
                for resource in held:
                    holder.pop(resource, None)
            for resource in reversed(held):
                locks[resource].release()

    second_order = ORDER if ordered else ORDER[::-1]
    threads = [threading.Thread(target=worker, args=("A", *ORDER), daemon=True),
               threading.Thread(target=worker, args=("B", *second_order), daemon=True)]
    log("Same order for both (prevention)" if ordered else "Opposite order (unsafe)")
    for t in threads:
        t.start()

    detected = False
    while any(t.is_alive() for t in threads):
        with guard:   # wait-for graph: A waits for B and B waits for A?
            cycle = (holder.get(wants.get("A")) == "B"
                     and holder.get(wants.get("B")) == "A")
        if cycle and not detected:
            detected = True
            log("DEADLOCK: A waits for B and B waits for A (circular wait)")
            stop.wait(2)               # leave it visible for a moment
            log("Recovery: aborting class B so class A can continue")
            abort["B"].set()
        threads[0].join(0.05)
        threads[1].join(0.05)
    log("Demo over" + ("" if detected else ": no deadlock occurred"))
    return detected
