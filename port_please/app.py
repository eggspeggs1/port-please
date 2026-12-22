from __future__ import annotations

import csv
import io
import sys
import webbrowser
from datetime import datetime

from PySide6.QtCore import Qt, QTimer, QThread, Signal, QSize
from PySide6.QtGui import QAction, QFont, QIcon, QKeySequence, QColor
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QFrame, QLabel, QPushButton, QVBoxLayout,
    QHBoxLayout, QGridLayout, QLineEdit, QComboBox, QTableWidget, QTableWidgetItem,
    QHeaderView, QAbstractItemView, QSplitter, QScrollArea, QMessageBox, QMenu,
    QStatusBar, QSizePolicy, QToolButton, QSpacerItem
)

from .backend import enumerate_endpoints, terminate_process


BG = "#0b1016"
SIDEBAR = "#101720"
SURFACE = "#141e29"
SURFACE_2 = "#192532"
SURFACE_3 = "#202e3c"
BORDER = "#263544"
TEXT = "#edf3f7"
MUTED = "#91a2b1"
FAINT = "#647585"
ACCENT = "#51d6a2"
ACCENT_DARK = "#183d32"
RED = "#ff7777"
FONT = "Segoe UI"


class ScanWorker(QThread):
    completed = Signal(object, object)

    def run(self):
        try:
            self.completed.emit(enumerate_endpoints(), None)
        except Exception as exc:
            self.completed.emit([], str(exc))


class StatCard(QFrame):
    def __init__(self, label, value="—"):
        super().__init__()
        self.setObjectName("statCard")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 14, 18, 15)
        layout.setSpacing(5)
        self.label = QLabel(label.upper())
        self.label.setObjectName("eyebrow")
        self.value = QLabel(value)
        self.value.setObjectName("statValue")
        layout.addWidget(self.label)
        layout.addWidget(self.value)


class PortPlease(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("PORT PLEASE")
        self.setMinimumSize(1040, 680)
        self.setWindowIcon(QIcon(self.resource_path("assets/port-please.ico")))
        self.rows = []
        self.visible = []
        self.selected = None
        self.current_view = "All endpoints"
        self.sort_column = 2
        self.sort_ascending = True
        self.auto_refresh = True
        self.worker = None
        self._build_menu()
        self._build_ui()
        self.setStatusBar(QStatusBar())
        self.statusBar().showMessage("Ready · scanning local endpoints")
        self.refresh()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._scheduled_refresh)
        self.timer.start(3000)
        QTimer.singleShot(150, self.showMaximized)

    @staticmethod
    def resource_path(relative):
        from pathlib import Path
        base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
        return str(base / relative)

    def _build_menu(self):
        view = self.menuBar().addMenu("&View")
        self.action_fullscreen = QAction("Enter &fullscreen", self, checkable=True)
        self.action_fullscreen.setShortcut(QKeySequence("F11"))
        self.action_fullscreen.triggered.connect(self.toggle_fullscreen)
        view.addAction(self.action_fullscreen)
        view.addSeparator()
        normal = QAction("&Windowed", self)
        normal.setShortcut(QKeySequence("Ctrl+Shift+W"))
        normal.triggered.connect(self.show_windowed)
        view.addAction(normal)
        maximized = QAction("&Maximized", self)
        maximized.setShortcut(QKeySequence("Ctrl+Shift+M"))
        maximized.triggered.connect(self.showMaximized)
        view.addAction(maximized)
        view.addSeparator()
        refresh = QAction("&Refresh now", self)
        refresh.setShortcut(QKeySequence("F5"))
        refresh.triggered.connect(self.refresh)
        view.addAction(refresh)

        help_menu = self.menuBar().addMenu("&Help")
        github = QAction("GitHub profile", self)
        github.triggered.connect(lambda: webbrowser.open("https://github.com/eggspeggs1"))
        help_menu.addAction(github)
        about = QAction("About PORT PLEASE", self)
        about.triggered.connect(self.show_about)
        help_menu.addAction(about)

    def _build_ui(self):
        host = QWidget()
        self.setCentralWidget(host)
        root = QHBoxLayout(host)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        self.sidebar = QFrame()
        self.sidebar.setObjectName("sidebar")
        self.sidebar.setFixedWidth(226)
        side = QVBoxLayout(self.sidebar)
        side.setContentsMargins(18, 24, 18, 18)
        side.setSpacing(8)

        brand_row = QHBoxLayout()
        mark = QLabel("P")
        mark.setObjectName("brandMark")
        mark.setFixedSize(38, 38)
        mark.setAlignment(Qt.AlignCenter)
        brand_text = QVBoxLayout()
        brand_text.setSpacing(1)
        brand = QLabel("PORT PLEASE")
        brand.setObjectName("brand")
        sub = QLabel("LOCAL PORT MONITOR")
        sub.setObjectName("brandSub")
        brand_text.addWidget(brand)
        brand_text.addWidget(sub)
        brand_row.addWidget(mark)
        brand_row.addLayout(brand_text)
        brand_row.addStretch()
        side.addLayout(brand_row)
        side.addSpacing(34)

        section = QLabel("WORKSPACE")
        section.setObjectName("eyebrow")
        side.addWidget(section)
        self.nav_buttons = {}
        for name, glyph in [("All endpoints", "◫"), ("Listening", "◉"), ("Processes", "⌘")]:
            button = QPushButton(f"  {glyph}     {name}")
            button.setObjectName("navButton")
            button.setCheckable(True)
            button.setCursor(Qt.PointingHandCursor)
            button.clicked.connect(lambda checked=False, n=name: self.set_view(n))
            side.addWidget(button)
            self.nav_buttons[name] = button
        self.nav_buttons["All endpoints"].setChecked(True)
        side.addStretch()

        local = QLabel("LOCAL · NO CLOUD")
        local.setObjectName("eyebrow")
        side.addWidget(local)
        version = QLabel("Version 2.0.1")
        version.setObjectName("muted")
        side.addWidget(version)
        link = QPushButton("github.com/eggspeggs1  ↗")
        link.setObjectName("githubLink")
        link.setCursor(Qt.PointingHandCursor)
        link.setToolTip("Open github.com/eggspeggs1")
        link.clicked.connect(lambda: webbrowser.open("https://github.com/eggspeggs1"))
        side.addWidget(link)
        root.addWidget(self.sidebar)

        self.main = QWidget()
        self.main.setObjectName("mainArea")
        main = QVBoxLayout(self.main)
        main.setContentsMargins(30, 24, 30, 20)
        main.setSpacing(0)

        header = QHBoxLayout()
        header.setSpacing(12)
        title_block = QVBoxLayout()
        title_block.setSpacing(4)
        title = QLabel("Network overview")
        title.setObjectName("pageTitle")
        subtitle = QLabel("See what is listening, connected, and using your local ports.")
        subtitle.setObjectName("muted")
        title_block.addWidget(title)
        title_block.addWidget(subtitle)
        header.addLayout(title_block)
        header.addStretch()
        self.auto_button = QPushButton("●  Auto refresh  ON")
        self.auto_button.setObjectName("toggleButton")
        self.auto_button.setCheckable(True)
        self.auto_button.setChecked(True)
        self.auto_button.clicked.connect(self.toggle_auto)
        self.copy_button = QPushButton("Copy visible")
        self.copy_button.setObjectName("secondaryButton")
        self.copy_button.clicked.connect(self.copy_visible)
        self.refresh_button = QPushButton("↻  Refresh")
        self.refresh_button.setObjectName("primaryButton")
        self.refresh_button.clicked.connect(self.refresh)
        header.addWidget(self.auto_button)
        header.addWidget(self.copy_button)
        header.addWidget(self.refresh_button)
        main.addLayout(header)
        main.addSpacing(24)

        stats = QGridLayout()
        stats.setHorizontalSpacing(12)
        stats.setVerticalSpacing(12)
        self.stat_total = StatCard("Endpoints")
        self.stat_tcp = StatCard("TCP")
        self.stat_udp = StatCard("UDP")
        self.stat_listen = StatCard("Listening")
        for i, card in enumerate([self.stat_total, self.stat_tcp, self.stat_udp, self.stat_listen]):
            stats.addWidget(card, 0, i)
        main.addLayout(stats)
        main.addSpacing(20)

        toolbar = QHBoxLayout()
        toolbar.setSpacing(10)
        self.search = QLineEdit()
        self.search.setPlaceholderText("Search process, PID, address or port…")
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(self.apply_filters)
        self.search.setMinimumWidth(180)
        toolbar.addWidget(self.search, 1)
        self.protocol = QComboBox()
        self.protocol.addItems(["All protocols", "TCP", "UDP"])
        self.protocol.currentTextChanged.connect(self.apply_filters)
        self.protocol.setMinimumWidth(145)
        toolbar.addWidget(self.protocol)
        self.state = QComboBox()
        self.state.addItems(["All states", "LISTEN", "ESTABLISHED", "BOUND", "TIME_WAIT", "CLOSE_WAIT"])
        self.state.currentTextChanged.connect(self.apply_filters)
        self.state.setMinimumWidth(150)
        toolbar.addWidget(self.state)
        main.addLayout(toolbar)
        main.addSpacing(13)

        self.workspace = QSplitter(Qt.Horizontal)
        self.workspace.setChildrenCollapsible(False)
        self.table_frame = QFrame()
        self.table_frame.setObjectName("tableFrame")
        table_layout = QVBoxLayout(self.table_frame)
        table_layout.setContentsMargins(0, 0, 0, 0)
        table_layout.setSpacing(0)
        table_top = QHBoxLayout()
        table_top.setContentsMargins(16, 13, 16, 12)
        table_title = QLabel("ENDPOINTS")
        table_title.setObjectName("eyebrow")
        self.count_label = QLabel("Waiting for scan…")
        self.count_label.setObjectName("muted")
        table_top.addWidget(table_title)
        table_top.addStretch()
        table_top.addWidget(self.count_label)
        table_layout.addLayout(table_top)

        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(["PROCESS", "LOCAL ENDPOINT", "REMOTE ENDPOINT", "PROTOCOL", "STATE"])
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().setVisible(False)
        self.table.verticalHeader().setDefaultSectionSize(42)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Interactive)
        self.table.horizontalHeader().setStretchLastSection(False)
        self.table.setColumnWidth(0, 190)
        self.table.setColumnWidth(1, 190)
        self.table.setColumnWidth(2, 190)
        self.table.setColumnWidth(3, 90)
        self.table.setColumnWidth(4, 125)
        self.table.itemSelectionChanged.connect(self.on_select)
        self.table.horizontalHeader().sectionClicked.connect(self.sort_by)
        self.table.cellDoubleClicked.connect(lambda *_: self.show_details_panel())
        table_layout.addWidget(self.table, 1)
        self.workspace.addWidget(self.table_frame)

        self.details = QFrame()
        self.details.setObjectName("detailsPanel")
        self.details.setMinimumWidth(320)
        self.details.setMaximumWidth(390)
        detail_layout = QVBoxLayout(self.details)
        detail_layout.setContentsMargins(16, 15, 16, 15)
        detail_layout.setSpacing(9)
        detail_head = QHBoxLayout()
        detail_title = QLabel("ENDPOINT DETAILS")
        detail_title.setObjectName("eyebrow")
        detail_head.addWidget(detail_title)
        detail_head.addStretch()
        close = QToolButton()
        close.setText("×")
        close.setObjectName("closeButton")
        close.clicked.connect(self.close_details)
        detail_head.addWidget(close)
        detail_layout.addLayout(detail_head)
        self.detail_process = QLabel("Select an endpoint")
        self.detail_process.setObjectName("detailTitle")
        self.detail_process.setWordWrap(True)
        detail_layout.addWidget(self.detail_process)
        self.detail_pid = QLabel("Endpoint information will appear here.")
        self.detail_pid.setObjectName("muted")
        detail_layout.addWidget(self.detail_pid)
        # Keep the six metadata cards inside a scroll area. Without this,
        # Qt can compress the cards to near-zero height on shorter screens.
        self.detail_scroll = QScrollArea()
        self.detail_scroll.setObjectName("detailScroll")
        self.detail_scroll.setWidgetResizable(True)
        self.detail_scroll.setFrameShape(QFrame.NoFrame)
        self.detail_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.detail_fields_host = QWidget()
        self.detail_fields = QVBoxLayout(self.detail_fields_host)
        self.detail_fields.setContentsMargins(0, 2, 3, 2)
        self.detail_fields.setSpacing(8)
        self.detail_fields.addStretch(1)
        self.detail_scroll.setWidget(self.detail_fields_host)
        detail_layout.addWidget(self.detail_scroll, 1)
        self.detail_copy = QPushButton("Copy endpoint details")
        self.detail_copy.setObjectName("secondaryButton")
        self.detail_copy.clicked.connect(self.copy_selected)
        detail_layout.addWidget(self.detail_copy)
        self.terminate_button = QPushButton("Terminate process…")
        self.terminate_button.setObjectName("dangerButton")
        self.terminate_button.clicked.connect(self.confirm_terminate)
        detail_layout.addWidget(self.terminate_button)
        self.details.hide()
        self.workspace.addWidget(self.details)
        self.workspace.setStretchFactor(0, 1)
        self.workspace.setStretchFactor(1, 0)
        main.addWidget(self.workspace, 1)
        main.addSpacing(10)

        foot = QHBoxLayout()
        self.status_text = QLabel("Ready")
        self.status_text.setObjectName("muted")
        self.updated_text = QLabel("Not yet updated")
        self.updated_text.setObjectName("muted")
        foot.addWidget(self.status_text)
        foot.addStretch()
        foot.addWidget(self.updated_text)
        main.addLayout(foot)
        root.addWidget(self.main, 1)

    def set_view(self, name):
        self.current_view = name
        for key, button in self.nav_buttons.items():
            button.setChecked(key == name)
        self.apply_filters()

    def toggle_auto(self):
        self.auto_refresh = self.auto_button.isChecked()
        self.auto_button.setText("●  Auto refresh  " + ("ON" if self.auto_refresh else "OFF"))
        self.status_text.setText("Automatic refresh " + ("enabled" if self.auto_refresh else "paused"))

    def _scheduled_refresh(self):
        if self.auto_refresh:
            self.refresh()

    def refresh(self):
        if self.worker is not None and self.worker.isRunning():
            return
        self.refresh_button.setEnabled(False)
        self.refresh_button.setText("Scanning…")
        self.status_text.setText("Scanning local endpoints…")
        self.worker = ScanWorker()
        self.worker.completed.connect(self._finish_refresh)
        self.worker.finished.connect(self._worker_finished)
        self.worker.start()

    def _worker_finished(self):
        self.refresh_button.setEnabled(True)
        self.refresh_button.setText("↻  Refresh")

    def _finish_refresh(self, data, error):
        if error:
            self.status_text.setText("Scan failed: " + error)
            return
        self.rows = data
        self.stat_total.value.setText(str(len(data)))
        self.stat_tcp.value.setText(str(sum(row.protocol == "TCP" for row in data)))
        self.stat_udp.value.setText(str(sum(row.protocol == "UDP" for row in data)))
        self.stat_listen.value.setText(str(sum(row.state == "LISTEN" for row in data)))
        self.updated_text.setText("Updated " + datetime.now().strftime("%H:%M:%S"))
        self.status_text.setText(f"Scan complete · {len(data)} endpoints found")
        self.apply_filters()

    def apply_filters(self, *_):
        query = self.search.text().strip().casefold()
        protocol = self.protocol.currentText()
        state = self.state.currentText()
        result = []
        for row in self.rows:
            text = " ".join(str(v) for v in (
                row.process, row.pid, row.local_address, row.local_port,
                row.remote_address, row.remote_port, row.protocol, row.state
            )).casefold()
            if query and query not in text:
                continue
            if protocol != "All protocols" and row.protocol != protocol:
                continue
            if state != "All states" and row.state != state:
                continue
            if self.current_view == "Listening" and row.state != "LISTEN":
                continue
            if self.current_view == "Processes" and row.pid is None:
                continue
            result.append(row)
        sort_keys = {
            0: lambda item: item.process.casefold(),
            1: lambda item: (item.local_port if item.local_port is not None else -1, item.local_address),
            2: lambda item: (item.remote_port if item.remote_port is not None else -1, item.remote_address),
            3: lambda item: item.protocol,
            4: lambda item: item.state,
        }
        result.sort(key=sort_keys[self.sort_column], reverse=not self.sort_ascending)
        self.visible = result
        self.table.setSortingEnabled(False)
        self.table.setRowCount(len(result))
        for i, row in enumerate(result):
            local = f"{row.local_address}:{row.local_port if row.local_port is not None else '—'}"
            remote = f"{row.remote_address}:{row.remote_port}" if row.remote_address else "—"
            values = [f"{row.process}  ·  {row.pid if row.pid is not None else '—'}",
                      local, remote, row.protocol, row.state]
            for col, value in enumerate(values):
                item = QTableWidgetItem(value)
                item.setData(Qt.UserRole, i)
                if col == 3:
                    item.setForeground(QColor(ACCENT if row.protocol == "TCP" else "#8ab9ff"))
                elif col == 4 and row.state == "LISTEN":
                    item.setForeground(QColor(ACCENT))
                self.table.setItem(i, col, item)
        self.count_label.setText(f"{len(result)} shown")
        self.table.resizeRowsToContents()
        if self.selected and self.selected not in result:
            self.selected = None
            self.close_details()

    def sort_by(self, column):
        if column == self.sort_column:
            self.sort_ascending = not self.sort_ascending
        else:
            self.sort_column = column
            self.sort_ascending = True
        self.apply_filters()

    def on_select(self):
        selected = self.table.selectionModel().selectedRows()
        if not selected:
            return
        index = selected[0].row()
        if 0 <= index < len(self.visible):
            self.selected = self.visible[index]
            self.populate_details(self.selected)
            self.details.show()

    def show_details_panel(self):
        if self.selected:
            self.details.show()

    def close_details(self):
        self.details.hide()
        self.table.clearSelection()

    def populate_details(self, row):
        self.detail_process.setText(row.process)
        self.detail_pid.setText(f"Process ID  ·  {row.pid if row.pid is not None else 'Unavailable'}")
        while self.detail_fields.count():
            item = self.detail_fields.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        fields = [
            ("PROTOCOL", row.protocol), ("STATE", row.state),
            ("LOCAL ADDRESS", row.local_address), ("LOCAL PORT", str(row.local_port if row.local_port is not None else "Unavailable")),
            ("REMOTE ADDRESS", row.remote_address or "Unavailable"),
            ("REMOTE PORT", str(row.remote_port if row.remote_port is not None else "Unavailable")),
        ]
        for label, value in fields:
            card = QFrame()
            card.setObjectName("detailCard")
            box = QVBoxLayout(card)
            card.setMinimumHeight(57)
            box.setContentsMargins(11, 8, 9, 8)
            box.setSpacing(4)
            caption = QLabel(label)
            caption.setObjectName("eyebrow")
            val_row = QHBoxLayout()
            val = QLabel(value)
            val.setObjectName("detailValue")
            val.setTextInteractionFlags(Qt.TextSelectableByMouse)
            val.setWordWrap(True)
            val.setMinimumHeight(20)
            copy = QToolButton()
            copy.setText("Copy")
            copy.setObjectName("copyTiny")
            copy.clicked.connect(lambda checked=False, v=value: self.copy_text(v))
            val_row.addWidget(val, 1)
            val_row.addWidget(copy)
            box.addWidget(caption)
            box.addLayout(val_row)
            self.detail_fields.addWidget(card)
        self.detail_fields.addStretch(1)
        self.detail_scroll.verticalScrollBar().setValue(0)
        self.terminate_button.setVisible(row.pid is not None)

    def row_text(self, row):
        return (
            f"Process: {row.process}\nPID: {row.pid if row.pid is not None else 'Unavailable'}\n"
            f"Protocol: {row.protocol}\nState: {row.state}\n"
            f"Local: {row.local_address}:{row.local_port if row.local_port is not None else '—'}\n"
            f"Remote: {row.remote_address}:{row.remote_port if row.remote_port is not None else '—'}"
        )

    def copy_text(self, value):
        QApplication.clipboard().setText(str(value))
        self.status_text.setText("Copied to clipboard")

    def copy_selected(self):
        if not self.selected:
            self.status_text.setText("Select an endpoint first")
            return
        self.copy_text(self.row_text(self.selected))

    def copy_visible(self):
        if not self.visible:
            self.status_text.setText("No visible endpoints to copy")
            return
        output = io.StringIO()
        writer = csv.writer(output, delimiter="\t", lineterminator="\n")
        writer.writerow(["Process", "PID", "Local address", "Local port", "Remote address",
                         "Remote port", "Protocol", "State"])
        for row in self.visible:
            writer.writerow([row.process, row.pid or "", row.local_address,
                             row.local_port if row.local_port is not None else "",
                             row.remote_address, row.remote_port if row.remote_port is not None else "",
                             row.protocol, row.state])
        self.copy_text(output.getvalue().rstrip())
        self.status_text.setText(f"Copied {len(self.visible)} endpoints")

    def confirm_terminate(self):
        row = self.selected
        if not row or row.pid is None:
            return
        answer = QMessageBox.question(
            self, "Confirm process termination",
            f"Request normal termination of {row.process} (PID {row.pid})?\n\n"
            "This can close an application or interrupt work. PORT PLEASE will not force-kill it.",
            QMessageBox.Yes | QMessageBox.Cancel, QMessageBox.Cancel
        )
        if answer != QMessageBox.Yes:
            return
        ok, message = terminate_process(row.pid, row.process)
        if ok:
            QMessageBox.information(self, "Process exited", message)
            self.refresh()
        else:
            QMessageBox.warning(self, "Could not terminate process", message)

    def toggle_fullscreen(self, checked=None):
        if self.isFullScreen():
            self.showMaximized()
            self.action_fullscreen.setChecked(False)
        else:
            self.showFullScreen()
            self.action_fullscreen.setChecked(True)

    def show_windowed(self):
        self.action_fullscreen.setChecked(False)
        self.showNormal()
        self.resize(1320, 860)
        self.center_window()

    def center_window(self):
        screen = self.screen().availableGeometry()
        frame = self.frameGeometry()
        frame.moveCenter(screen.center())
        self.move(frame.topLeft())

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape and self.isFullScreen():
            self.showMaximized()
            self.action_fullscreen.setChecked(False)
            event.accept()
            return
        super().keyPressEvent(event)

    def show_about(self):
        QMessageBox.about(
            self, "About PORT PLEASE",
            "<h2>PORT PLEASE</h2><p>Local endpoint monitor for Windows.</p>"
            "<p>Scans TCP connections and UDP bindings visible to your Windows user. "
            "No cloud service, account or telemetry.</p><p>Version 2.0.1</p>"
        )


def run():
    app = QApplication.instance() or QApplication(sys.argv)
    app.setApplicationName("PORT PLEASE")
    app.setOrganizationName("PORT PLEASE")
    app.setFont(QFont(FONT, 10))
    app.setStyle("Fusion")
    app.setStyleSheet(STYLESHEET)
    window = PortPlease()
    window.show()
    sys.exit(app.exec())


STYLESHEET = f"""
QMainWindow, QWidget#mainArea {{ background: {BG}; color: {TEXT}; }}
QMenuBar {{ background: {SIDEBAR}; color: {MUTED}; padding: 4px 8px; border-bottom: 1px solid {BORDER}; }}
QMenuBar::item {{ padding: 6px 10px; border-radius: 5px; }}
QMenuBar::item:selected, QMenu {{ background: {SURFACE}; color: {TEXT}; }}
QMenu::item {{ padding: 7px 24px; }}
QMenu::item:selected {{ background: {SURFACE_3}; }}
QFrame#sidebar {{ background: {SIDEBAR}; border-right: 1px solid {BORDER}; }}
QLabel#brandMark {{ background: {ACCENT}; color: #092017; border-radius: 11px; font-size: 21px; font-weight: 800; }}
QLabel#brand {{ color: {TEXT}; font-size: 14px; font-weight: 800; letter-spacing: 1px; }}
QLabel#brandSub {{ color: {FAINT}; font-size: 8px; font-weight: 700; letter-spacing: 1px; }}
QLabel#eyebrow {{ color: {FAINT}; font-size: 9px; font-weight: 700; letter-spacing: 1px; }}
QLabel#muted {{ color: {MUTED}; font-size: 10px; }}
QLabel#pageTitle {{ color: {TEXT}; font-size: 25px; font-weight: 700; }}
QLabel#statValue {{ color: {TEXT}; font-size: 25px; font-weight: 700; }}
QFrame#statCard, QFrame#tableFrame, QFrame#detailsPanel {{ background: {SURFACE}; border: 1px solid {BORDER}; border-radius: 12px; }}
QFrame#detailCard {{ background: {SURFACE_2}; border: 1px solid {BORDER}; border-radius: 8px; }}
QScrollArea#detailScroll {{ background: transparent; border: 0; }}
QLabel#detailTitle {{ color: {TEXT}; font-size: 18px; font-weight: 700; }}
QLabel#detailValue {{ color: {TEXT}; font-size: 11px; }}
QPushButton {{ border: 0; border-radius: 7px; padding: 9px 13px; font-size: 10px; font-weight: 600; }}
QPushButton#primaryButton {{ background: {ACCENT}; color: #082016; }}
QPushButton#primaryButton:hover {{ background: #78e6ba; }}
QPushButton#secondaryButton, QPushButton#toggleButton {{ background: {SURFACE_3}; color: {TEXT}; border: 1px solid {BORDER}; }}
QPushButton#secondaryButton:hover, QPushButton#toggleButton:hover {{ background: #2a3b4a; }}
QPushButton#toggleButton:checked {{ color: {ACCENT}; }}
QPushButton#dangerButton {{ background: #39252a; color: {RED}; border: 1px solid #60343d; }}
QPushButton#navButton {{ text-align: left; background: transparent; color: {MUTED}; padding: 12px 10px; font-size: 11px; }}
QPushButton#navButton:hover {{ background: {SURFACE_2}; color: {TEXT}; }}
QPushButton#navButton:checked {{ background: {ACCENT_DARK}; color: {ACCENT}; }}
QPushButton#githubLink {{ text-align: left; background: transparent; color: {ACCENT}; padding: 5px 0; font-size: 10px; }}
QPushButton#githubLink:hover {{ color: #9cebc9; }}
QToolButton#closeButton {{ background: transparent; color: {MUTED}; font-size: 19px; padding: 2px 7px; }}
QToolButton#copyTiny {{ background: {SURFACE_3}; color: {ACCENT}; padding: 4px 7px; font-size: 9px; }}
QLineEdit, QComboBox {{ background: {SURFACE}; color: {TEXT}; border: 1px solid {BORDER}; border-radius: 7px; padding: 10px 11px; font-size: 10px; selection-background-color: {ACCENT_DARK}; }}
QLineEdit:focus, QComboBox:focus {{ border: 1px solid {ACCENT}; }}
QComboBox::drop-down {{ border: 0; width: 25px; }}
QComboBox QAbstractItemView {{ background: {SURFACE}; color: {TEXT}; selection-background-color: {SURFACE_3}; border: 1px solid {BORDER}; }}
QTableWidget {{ background: {SURFACE}; alternate-background-color: #17222d; color: {TEXT}; border: 0; gridline-color: {BORDER}; font-size: 10px; selection-background-color: {ACCENT_DARK}; selection-color: {TEXT}; }}
QHeaderView::section {{ background: {SURFACE_2}; color: {FAINT}; border: 0; border-bottom: 1px solid {BORDER}; padding: 11px 9px; font-size: 9px; font-weight: 700; }}
QTableWidget::item {{ padding: 6px; border-bottom: 1px solid #202d39; }}
QTableWidget::item:selected {{ background: {ACCENT_DARK}; }}
QScrollBar:vertical {{ background: {SURFACE}; width: 10px; margin: 2px; }}
QScrollBar::handle:vertical {{ background: {SURFACE_3}; min-height: 25px; border-radius: 4px; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
QStatusBar {{ background: {SIDEBAR}; color: {MUTED}; border-top: 1px solid {BORDER}; font-size: 9px; }}
"""

if __name__ == "__main__":
    run()
