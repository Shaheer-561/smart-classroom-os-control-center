"""Small shared widgets."""
from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import (QHeaderView, QTableWidget, QTableWidgetItem, QWidget)

COLORS = ["#8ecae6", "#ffb703", "#90be6d", "#f4a6c1", "#c3b1e1", "#f9844a"]


def make_table(headers):
    table = QTableWidget(0, len(headers))
    table.setHorizontalHeaderLabels(headers)
    table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
    table.verticalHeader().hide()
    table.setEditTriggers(QTableWidget.NoEditTriggers)
    table.setAlternatingRowColors(True)
    return table


def fill(table, rows):
    table.setRowCount(len(rows))
    for r, row in enumerate(rows):
        for c, value in enumerate(row):
            table.setItem(r, c, QTableWidgetItem(str(value)))


class GanttChart(QWidget):
    def __init__(self):
        super().__init__()
        self.segments = []
        self.setMinimumHeight(80)

    def set_segments(self, segments):
        self.segments = segments
        self.update()

    def paintEvent(self, event):
        if not self.segments:
            return
        painter = QPainter(self)
        text = self.palette().windowText().color()
        total = self.segments[-1][2]
        scale = (self.width() - 40) / total
        pids = sorted({s[0] for s in self.segments if s[0] != "Idle"})
        for pid, start, end in self.segments:
            box = QRectF(10 + start * scale, 10, (end - start) * scale, 40)
            color = "#cccccc" if pid == "Idle" else COLORS[pids.index(pid) % len(COLORS)]
            painter.fillRect(box, QColor(color))
            painter.setPen(QColor("black"))
            painter.drawRect(box)
            painter.drawText(box, Qt.AlignCenter, pid)
            painter.setPen(text)
            painter.drawText(int(box.left()) - 4, 68, str(start))
        painter.drawText(int(10 + total * scale) - 8, 68, str(total))
