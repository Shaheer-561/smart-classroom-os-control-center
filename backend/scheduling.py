"""CPU scheduling (FCFS and Round Robin). Separate from resource allocation:
here time is just a number, and no threads are involved.
"""
from collections import deque
from dataclasses import dataclass


@dataclass(frozen=True)
class Process:
    pid: str
    arrival: int
    burst: int


@dataclass
class Schedule:
    gantt: list   # (pid or "Idle", start, end)
    rows: list    # dicts, one per process, in input order
    average_waiting: float
    average_turnaround: float


def _validate(processes):
    if not processes:
        raise ValueError("add at least one process")
    if len({p.pid for p in processes}) != len(processes):
        raise ValueError("process IDs must be unique")
    for p in processes:
        if not p.pid or p.arrival < 0 or p.burst <= 0:
            raise ValueError(f"{p.pid or '?'}: need an ID, arrival >= 0, burst > 0")


def _result(processes, gantt, done):
    rows = []
    for p in processes:
        turnaround = done[p.pid] - p.arrival       # TAT = completion - arrival
        rows.append({"pid": p.pid, "arrival": p.arrival, "burst": p.burst,
                     "completion": done[p.pid], "turnaround": turnaround,
                     "waiting": turnaround - p.burst})   # WT = TAT - burst
    n = len(rows)
    return Schedule(gantt, rows, sum(r["waiting"] for r in rows) / n,
                    sum(r["turnaround"] for r in rows) / n)


def fcfs(processes):
    _validate(processes)
    time, gantt, done = 0, [], {}
    for p in sorted(processes, key=lambda p: p.arrival):   # stable for ties
        if time < p.arrival:
            gantt.append(("Idle", time, p.arrival))
            time = p.arrival
        gantt.append((p.pid, time, time + p.burst))
        time += p.burst
        done[p.pid] = time
    return _result(processes, gantt, done)


def round_robin(processes, quantum):
    _validate(processes)
    if quantum <= 0:
        raise ValueError("time quantum must be positive")
    pending = deque(sorted(processes, key=lambda p: p.arrival))
    ready, remaining = deque(), {p.pid: p.burst for p in processes}
    time, gantt, done = 0, [], {}

    def admit():
        while pending and pending[0].arrival <= time:
            ready.append(pending.popleft())

    while pending or ready:
        admit()
        if not ready:
            gantt.append(("Idle", time, pending[0].arrival))
            time = pending[0].arrival
            continue
        p = ready.popleft()
        run = min(quantum, remaining[p.pid])
        gantt.append((p.pid, time, time + run))
        time += run
        remaining[p.pid] -= run
        admit()                  # new arrivals queue BEFORE the preempted one
        if remaining[p.pid]:
            ready.append(p)
        else:
            done[p.pid] = time
    return _result(processes, gantt, done)


SAMPLE = [Process("P1", 0, 5), Process("P2", 1, 3),
          Process("P3", 2, 8), Process("P4", 3, 6)]
