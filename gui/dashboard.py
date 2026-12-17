"""Live dashboard. Everything shown is read from the real backend."""
import time

from PySide6.QtCore import QObject, Qt, QTimer, Signal
from PySide6.QtWidgets import (QGridLayout, QGroupBox, QHBoxLayout, QLabel,
                               QPlainTextEdit, QPushButton,
                               QVBoxLayout, QWidget)

from backend.simulation import Simulation
from gui.widgets import fill, make_table


class Bridge(QObject):
    """Carries log lines from worker threads to the GUI thread."""
    line = Signal(int, str)   # run number, text


class Dashboard(QWidget):
    def __init__(self):
        super().__init__()
        self.run_id = 0
        self.bridge = Bridge()
        # Queued: the slot ALWAYS runs later on the GUI thread, never while a
        # worker (or submit) still holds the resource manager's mutex.
        self.bridge.line.connect(self.on_line, Qt.QueuedConnection)
        layout = QVBoxLayout(self)

        buttons = QHBoxLayout()
        self.start_button = QPushButton("Start")
        self.pause_button = QPushButton("Pause")
        reset_button = QPushButton("Reset")
        self.status = QLabel()
        self.status.setObjectName("statusLabel")
        self.start_button.clicked.connect(self.start)
        self.pause_button.clicked.connect(self.toggle_pause)
        reset_button.clicked.connect(self.reset)
        for widget in (self.start_button, self.pause_button, reset_button, self.status):
            buttons.addWidget(widget)
        buttons.addStretch()
        layout.addLayout(buttons)

        grid = QGridLayout()
        self.queue_label = QLabel()
        self.queue_label.setWordWrap(True)
        self.stats = make_table(["Class", "Waited (s)", "Turnaround (s)"])
        self.log_box = QPlainTextEdit(readOnly=True)
        for row, col, title, widget in (
                (0, 0, "FIFO dispatch queue (front first)", self.queue_label),
                (0, 1, "Class run summary", self.stats),
                (1, 0, "Live simulation event log", self.log_box)):
            box = QGroupBox(title)
            QVBoxLayout(box).addWidget(widget)
            grid.addWidget(box, row, col, 1, 2 if row == 2 else 1)
        grid.setColumnStretch(0, 1)
        grid.setColumnStretch(1, 1)
        layout.addLayout(grid)

        self.timer = QTimer(self, interval=100)
        self.timer.timeout.connect(self.refresh)
        self.new_simulation()
        self.timer.start()

    def new_simulation(self):
        self.run_id += 1
        run = self.run_id
        self.sim = Simulation(on_log=lambda text: self.bridge.line.emit(run, text))
        self.log_box.clear()
        self.refresh()

    def on_line(self, run, text):
        if run == self.run_id:          # ignore leftovers from before a reset
            self.log_box.appendPlainText(text)
            self.refresh()

    def start(self):
        self.sim.start()
        self.refresh()

    def toggle_pause(self):
        self.sim.resume() if self.sim.paused else self.sim.pause()
        self.refresh()

    def reset(self):
        self.sim.stop()
        self.new_simulation()

    def refresh(self):
        sim = self.sim
        state = sim.manager.snapshot()
        self.queue_label.setText("  →  ".join(state["queue"]) or "Queue empty")
        fill(self.stats, [(c, f"{w:.2f}", f"{total:.2f}")
                          for c, w, total in sim.statistics()])

        self.start_button.setEnabled(not sim.started)
        self.pause_button.setEnabled(sim.running)
        self.pause_button.setText("Resume" if sim.paused else "Pause")
        if not sim.started:
            self.status.setText("Ready")
        elif sim.running:
            self.status.setText("Paused" if sim.paused else "Running")
        else:
            done = sum(t.completed for t in sim.threads)
            self.status.setText(f"Finished: {done} of {len(sim.threads)} completed")
