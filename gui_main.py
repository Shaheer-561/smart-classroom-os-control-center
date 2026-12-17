"""Start the desktop application: python gui_main.py"""
import sys

from PySide6.QtWidgets import (QApplication, QHBoxLayout, QListWidget,
                               QMainWindow, QStackedWidget, QWidget)

from gui.dashboard import Dashboard
from gui.deadlock_tab import DeadlockTab
from gui.live_pages import HostMonitorView, ResourceManagerView, ThreadMonitor
from gui.scheduling_tab import SchedulingTab, sample_model


APP_STYLE = """
QMainWindow, QWidget { background:#0b1220; color:#dbe5f3; font-family:"Segoe UI"; font-size:10pt; }
QListWidget { background:#101a2b; border:1px solid #22314a; border-radius:12px; padding:8px; outline:0; }
QListWidget::item { padding:13px 12px; margin:3px 0; border-radius:8px; color:#91a3bb; }
QListWidget::item:selected { background:#183748; color:#67e8d5; font-weight:700; }
QListWidget::item:hover { background:#17263a; }
QGroupBox { background:#111c2e; border:1px solid #23334b; border-radius:12px; margin-top:14px; padding:13px 10px 10px; font-weight:600; }
QGroupBox::title { subcontrol-origin:margin; left:13px; padding:0 6px; color:#9db0c9; }
QPushButton { background:#0e9f91; color:#f4fffd; border:0; border-radius:8px; padding:9px 16px; font-weight:700; }
QPushButton:hover { background:#12b5a4; } QPushButton:disabled { background:#344256; color:#8796a9; }
QTableWidget, QTableView, QPlainTextEdit { background:#0e1828; alternate-background-color:#121f32; color:#dbe5f3; border:1px solid #23334b; border-radius:8px; gridline-color:#1d2b40; selection-background-color:#174c50; }
QHeaderView::section { background:#17253a; color:#9fb2ca; border:0; padding:8px 5px; font-weight:700; }
QTableWidget::item, QTableView::item { padding:5px; }
QProgressBar { background:#1d2b40; color:#c8d6e8; border:0; border-radius:7px; min-height:20px; text-align:center; }
QProgressBar::chunk { background:#0e9f91; border-radius:7px; }
QSpinBox { background:#0e1828; border:1px solid #2b3b54; border-radius:7px; padding:5px; color:#dbe5f3; }
QLabel#statusLabel { background:#12342f; color:#62dfce; border-radius:12px; padding:5px 12px; font-weight:700; }
"""


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Smart Classroom OS Control Center")
        self.resize(1400, 850)
        self.dashboard, self.deadlock = Dashboard(), DeadlockTab()
        self.thread_monitor = ThreadMonitor(self.dashboard.sim)
        self.resource_manager = ResourceManagerView(self.dashboard.sim)
        self.host_monitor = HostMonitorView()
        model = sample_model()
        self.navigation = QListWidget()
        self.navigation.setFixedWidth(205)
        self.pages = QStackedWidget()
        entries = [
            ("Dashboard", self.dashboard),
            ("Thread Monitor", self.thread_monitor),
            ("Resource Manager", self.resource_manager),
            ("Host Monitor", self.host_monitor),
            ("FCFS Scheduling", SchedulingTab(model, False)),
            ("Round Robin", SchedulingTab(model, True)),
            ("Deadlock Demo", self.deadlock),
        ]
        for title, page in entries:
            self.navigation.addItem(title)
            self.pages.addWidget(page)
        self.navigation.currentRowChanged.connect(self.pages.setCurrentIndex)
        self.navigation.setCurrentRow(0)
        shell = QWidget()
        layout = QHBoxLayout(shell)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(14)
        layout.addWidget(self.navigation)
        layout.addWidget(self.pages, 1)
        self.setCentralWidget(shell)

    def closeEvent(self, event):
        self.dashboard.sim.stop()
        self.deadlock.shutdown()
        super().closeEvent(event)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setStyleSheet(APP_STYLE)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())
