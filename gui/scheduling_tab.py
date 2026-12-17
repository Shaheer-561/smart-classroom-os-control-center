"""FCFS and Round Robin screens. Both edit the SAME process table."""
from PySide6.QtGui import QStandardItem, QStandardItemModel
from PySide6.QtWidgets import (QHBoxLayout, QLabel, QPushButton, QSpinBox,
                               QTableView, QVBoxLayout, QWidget)

from backend.scheduling import SAMPLE, Process, fcfs, round_robin
from gui.widgets import GanttChart, fill, make_table


def sample_model():
    model = QStandardItemModel(0, 3)
    model.setHorizontalHeaderLabels(["Process ID", "Arrival time", "Burst time"])
    for p in SAMPLE:
        model.appendRow([QStandardItem(str(v)) for v in (p.pid, p.arrival, p.burst)])
    return model


class SchedulingTab(QWidget):
    def __init__(self, model, use_round_robin):
        super().__init__()
        self.model, self.use_rr = model, use_round_robin
        layout = QVBoxLayout(self)
        view = QTableView()
        view.setModel(model)
        layout.addWidget(view)

        row = QHBoxLayout()
        add = QPushButton("Add process")
        add.clicked.connect(lambda: model.appendRow(
            [QStandardItem(v) for v in (f"P{model.rowCount() + 1}", "0", "1")]))
        remove = QPushButton("Remove selected")
        remove.clicked.connect(lambda: model.removeRow(view.currentIndex().row()))
        row.addWidget(add)
        row.addWidget(remove)
        self.quantum = QSpinBox(minimum=1, maximum=100, value=2)
        if use_round_robin:
            row.addWidget(QLabel("Time quantum"))
            row.addWidget(self.quantum)
        run = QPushButton("Run schedule")
        run.clicked.connect(self.run)
        row.addWidget(run)
        row.addStretch()
        layout.addLayout(row)

        self.chart = GanttChart()
        self.table = make_table(["PID", "Arrival", "Burst", "Completion",
                                 "Turnaround", "Waiting"])
        self.summary = QLabel("Press Run schedule")
        layout.addWidget(self.chart)
        layout.addWidget(self.table)
        layout.addWidget(self.summary)

    def run(self):
        try:
            processes = [Process(self.model.item(i, 0).text().strip(),
                                 int(self.model.item(i, 1).text()),
                                 int(self.model.item(i, 2).text()))
                         for i in range(self.model.rowCount())]
            result = (round_robin(processes, self.quantum.value())
                      if self.use_rr else fcfs(processes))
        except ValueError as error:
            self.chart.set_segments([])
            self.table.setRowCount(0)
            self.summary.setText(f"Check the input: {error}")
            return
        self.chart.set_segments(result.gantt)
        fill(self.table, [list(r.values()) for r in result.rows])
        self.summary.setText(
            f"Average waiting time: {result.average_waiting:.2f}    "
            f"Average turnaround time: {result.average_turnaround:.2f}")
