"""Runs the deadlock demo in a background thread."""
import threading

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (QHBoxLayout, QLabel, QPlainTextEdit, QPushButton,
                               QVBoxLayout, QWidget)

from backend.deadlock_demo import run_demo


class DeadlockTab(QWidget):
    line = Signal(str)

    def __init__(self):
        super().__init__()
        self.thread = None
        self.stop_event = threading.Event()
        layout = QVBoxLayout(self)
        note = QLabel("Two classes each need the projector and microphone. Opposite "
                      "acquisition order causes circular wait; one fixed order prevents it.")
        note.setWordWrap(True)
        layout.addWidget(note)
        row = QHBoxLayout()
        self.buttons = []
        for text, ordered in (("Run unsafe (deadlock)", False),
                              ("Run safe (fixed order)", True)):
            button = QPushButton(text)
            button.clicked.connect(lambda _=False, o=ordered: self.run(o))
            row.addWidget(button)
            self.buttons.append(button)
        row.addStretch()
        layout.addLayout(row)
        self.log_box = QPlainTextEdit(readOnly=True)
        layout.addWidget(self.log_box)
        self.line.connect(self.on_line, Qt.QueuedConnection)

    def run(self, ordered):
        if self.thread and self.thread.is_alive():
            return
        self.log_box.clear()
        for button in self.buttons:
            button.setEnabled(False)
        self.thread = threading.Thread(
            target=run_demo, args=(ordered, self.line.emit, self.stop_event), daemon=True)
        self.thread.start()

    def on_line(self, text):
        self.log_box.appendPlainText(text)
        if text.startswith("Demo over"):
            for button in self.buttons:
                button.setEnabled(True)

    def shutdown(self):
        self.stop_event.set()
        if self.thread:
            self.thread.join(timeout=3)
