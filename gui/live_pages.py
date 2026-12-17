"""Dedicated live views backed by the active Simulation and ResourceManager."""
import time

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import (QGridLayout, QGroupBox, QLabel, QProgressBar,
                               QVBoxLayout, QWidget)

from backend.resources import ResourceType
from backend.host_monitor import HostMonitor, admission_advice
from gui.widgets import fill, make_table


class ThreadMonitor(QWidget):
    def __init__(self, simulation):
        super().__init__()
        self.simulation = simulation
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Live Python worker threads • sampled from the active simulation"))
        self.table = make_table(["Class", "Python thread ID", "State", "Operation",
                                 "Requesting", "Held resources", "Wait (s)", "Run (s)"])
        layout.addWidget(self.table)
        self.timer = QTimer(self, interval=150)
        self.timer.timeout.connect(self.refresh)
        self.timer.start()
        self.refresh()

    def refresh(self):
        sim = self.simulation
        snapshot = sim.manager.snapshot()
        now = time.monotonic()
        rows = []
        for thread in sim.threads:
            waiting = snapshot["waiting"].get(thread.name)
            held = snapshot["allocations"].get(thread.name, ())
            state = thread.state.upper() if sim.started else "CREATED"
            if thread.state == "Queued" and waiting:
                state = "BLOCKED"
            elif thread.state == "Queued" and snapshot["queue"][:1] == (thread.name,):
                state = "RUNNING"
            operation = ("Waiting for FIFO turn" if sim.started and not thread.requested_at
                         else f"Waiting for {waiting.label}" if waiting
                         else "Lecture in progress" if thread.granted_at and not thread.finished_at
                         else "Lecture completed" if thread.completed
                         else "Request resources" if sim.started else "Not started")
            waited = max(0, (thread.granted_at or now) - thread.requested_at) if thread.requested_at else 0
            ran = max(0, (thread.finished_at or now) - thread.granted_at) if thread.granted_at else 0
            rows.append((thread.name, thread.ident or "—", state, operation,
                         waiting.label if waiting else "—",
                         ", ".join(r.label for r in held) or "—",
                         f"{waited:.2f}", f"{ran:.2f}"))
        fill(self.table, rows)


class ResourceManagerView(QWidget):
    def __init__(self, simulation):
        super().__init__()
        self.simulation = simulation
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Semaphore capacity, ownership, and waiters from the live backend"))
        self.grid = QGridLayout()
        self.cards = {}
        for index, resource in enumerate(ResourceType):
            card = QGroupBox(resource.label)
            card_layout = QVBoxLayout(card)
            bar = QProgressBar()
            owners = QLabel()
            waiters = QLabel()
            owners.setWordWrap(True)
            waiters.setWordWrap(True)
            card_layout.addWidget(bar)
            card_layout.addWidget(owners)
            card_layout.addWidget(waiters)
            self.grid.addWidget(card, index // 2, index % 2)
            self.cards[resource] = (bar, owners, waiters)
        layout.addLayout(self.grid)
        self.queue = make_table(["FIFO position", "Class", "Current wait"])
        layout.addWidget(QLabel("Dispatcher queue: only the head may acquire next"))
        layout.addWidget(self.queue)
        self.timer = QTimer(self, interval=150)
        self.timer.timeout.connect(self.refresh)
        self.timer.start()
        self.refresh()

    def refresh(self):
        snapshot = self.simulation.manager.snapshot()
        now = time.monotonic()
        for resource, (bar, owners_label, waiters_label) in self.cards.items():
            capacity = snapshot["capacity"][resource]
            free = snapshot["available"][resource]
            bar.setMaximum(max(1, capacity))
            bar.setValue(capacity - free)
            bar.setFormat(f"{capacity - free} allocated  •  {free} available  •  {capacity} total")
            owners = [f"{class_id} (unit {unit + 1})"
                      for class_id, held in snapshot["allocations"].items()
                      for unit, item in enumerate(held) if item == resource]
            owners_label.setText("Owners: " + (", ".join(owners) or "None"))
            waiters = [class_id for class_id, item in snapshot["waiting"].items()
                       if item == resource]
            waiters_label.setText("Waiting: " + (", ".join(waiters) or "None"))
        rows = []
        for position, class_id in enumerate(snapshot["queue"], 1):
            thread = next((t for t in self.simulation.threads if t.name == class_id), None)
            waited = (now - thread.requested_at) if thread and thread.requested_at else 0
            rows.append((position, class_id, f"{waited:.2f} s"))
        fill(self.queue, rows)


class HostMonitorView(QWidget):
    """Live PC telemetry and transparent, advisory admission policy."""
    def __init__(self):
        super().__init__()
        self.monitor = HostMonitor()
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Read-only view of this PC • native Windows CPU and memory counters"))
        self.cpu = QLabel("CPU: sampling…")
        self.memory = QLabel("Memory: sampling…")
        self.processors = QLabel("Logical processors: —")
        self.policy = QGroupBox("Admission adviser")
        policy_layout = QVBoxLayout(self.policy)
        self.decision = QLabel("Collecting host telemetry…")
        self.decision.setStyleSheet("font-size:16pt; font-weight:700; color:#62dfce;")
        self.explanation = QLabel()
        self.explanation.setWordWrap(True)
        policy_layout.addWidget(self.decision)
        policy_layout.addWidget(self.explanation)
        layout.addWidget(self.cpu)
        layout.addWidget(self.memory)
        layout.addWidget(self.processors)
        layout.addWidget(self.policy)
        note = QLabel("Policy thresholds: defer at CPU ≥85% or memory ≥90%; advise caution at CPU ≥70% or memory ≥80%. This is an explanation for the next workload, not an OS control action.")
        note.setWordWrap(True)
        layout.addWidget(note)
        layout.addStretch()
        self.timer = QTimer(self, interval=1000)
        self.timer.timeout.connect(self.refresh)
        self.timer.start()
        self.refresh()

    def refresh(self):
        sample = self.monitor.sample()
        if not sample["available"]:
            self.cpu.setText("CPU: unavailable")
            self.memory.setText(sample["reason"])
            self.decision.setText("Host telemetry unavailable")
            self.explanation.setText("The adviser needs Windows CPU and memory counters.")
            return
        cpu = sample["cpu_percent"]
        memory = sample["memory_percent"]
        self.cpu.setText("CPU: sampling baseline…" if cpu is None
                         else f"CPU utilization: {cpu:.1f}%")
        self.memory.setText(
            f"Memory: {sample['memory_used_gb']:.1f} / "
            f"{sample['memory_total_gb']:.1f} GB used ({memory:.0f}%)")
        self.processors.setText(f"Logical processors: {sample['logical_processors']}")
        title, explanation = admission_advice(cpu, memory)
        self.decision.setText(title)
        self.explanation.setText(explanation)
