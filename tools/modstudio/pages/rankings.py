"""Rankings: the national-team and club tables (tools/rankings.py).

Reads the world's rankings.json (or the sample base when the world has none),
shows the global table and each confederation, and can import a JSON/CSV base
or export the current one.  The native module will keep the same file current
after matches; this page is the viewer and the manual import.
"""

import csv
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

import rankings as RK
from ..i18n import _


class RankingView(QWidget):
    def __init__(self, book, clubs=False):
        super().__init__()
        self.book = book
        self.clubs = clubs
        v = QVBoxLayout(self)
        v.setContentsMargins(0, 8, 0, 0)
        top = QHBoxLayout()
        self.combo = QComboBox()
        self.combo.addItem(_("All confederations"))
        for c in RK.CONFS:
            self.combo.addItem(c)
        self.search = QLineEdit()
        self.search.setPlaceholderText(_("Search a name"))
        self.note = QLabel("")
        top.addWidget(self.combo)
        top.addWidget(self.search, 1)
        top.addWidget(self.note)
        v.addLayout(top)
        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(
            ["#", _("Name"), _("Confederation"), _("Points"), _("Played")]
        )
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.verticalHeader().setVisible(False)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.setColumnWidth(0, 44)
        self.table.setColumnWidth(1, 360)
        self.table.setColumnWidth(2, 120)
        self.table.setColumnWidth(3, 100)
        v.addWidget(self.table, 1)
        self.combo.currentTextChanged.connect(self.refresh)
        self.search.textChanged.connect(self.refresh)
        self.refresh()

    def set_book(self, book):
        self.book = book
        self.refresh()

    def refresh(self):
        conf = self.combo.currentText()
        if conf == _("All confederations"):
            conf = None
        rows = self.book.ranked(self.clubs, conf, self.search.text())
        self.note.setText("%d" % len(rows))
        self.table.setRowCount(len(rows))
        for i, e in enumerate(rows):
            vals = [
                str(e.get("_rank", i + 1)),
                e.get("name", ""),
                e.get("conf", "?"),
                "%.1f" % float(e.get("points", 0)),
                str(e.get("played", 0)),
            ]
            for k, text in enumerate(vals):
                it = QTableWidgetItem(text)
                if k in (0, 3, 4):
                    it.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
                self.table.setItem(i, k, it)


class RankingsDialog(QDialog):
    def __init__(self, app, parent=None):
        super().__init__(parent)
        self.app = app
        self.setWindowTitle(_("Rankings"))
        self.resize(860, 620)
        self.path = self._world_path()
        self.book = self._load()
        v = QVBoxLayout(self)
        head = QLabel(
            _(
                "National teams and clubs by confederation. The same file is the base the game updates after matches."
            )
        )
        head.setWordWrap(True)
        v.addWidget(head)
        self.tabs = QTabWidget()
        self.nat = RankingView(self.book, clubs=False)
        self.clb = RankingView(self.book, clubs=True)
        self.tabs.addTab(self.nat, _("National teams"))
        self.tabs.addTab(self.clb, _("Clubs"))
        v.addWidget(self.tabs, 1)
        row = QHBoxLayout()
        b_import = QPushButton(_("Import base..."))
        b_import.clicked.connect(self.import_base)
        b_export = QPushButton(_("Export..."))
        b_export.clicked.connect(self.export_base)
        b_close = QPushButton(_("Close"))
        b_close.clicked.connect(self.accept)
        row.addWidget(b_import)
        row.addWidget(b_export)
        row.addStretch(1)
        row.addWidget(b_close)
        v.addLayout(row)

    def _world_path(self):
        try:
            world = self.app.project.recipe.get("world")
            root = getattr(self.app.game, "livecpk_dir", None)
            if world and root:
                return Path(root) / world / "rankings.json"
        except Exception:
            pass
        return Path(__file__).resolve().parents[3] / "data" / "rankings.json"

    def _sample_path(self):
        return Path(__file__).resolve().parents[3] / "data" / "rankings_sample.json"

    def _load(self):
        path = self.path if self.path.exists() else self._sample_path()
        try:
            return RK.Book.load(path)
        except Exception:
            return RK.Book()

    def _refresh(self):
        self.nat.set_book(self.book)
        self.clb.set_book(self.book)

    def import_base(self):
        path, _f = QFileDialog.getOpenFileName(
            self, _("Import a ranking base"), "", _("Ranking files (*.json *.csv)")
        )
        if not path:
            return
        try:
            if path.lower().endswith(".csv"):
                nat, clb = [], []
                with open(path, newline="", encoding="utf-8-sig") as f:
                    for r in csv.DictReader(f):
                        e = RK.entry(
                            r.get("id", 0),
                            r.get("name", ""),
                            r.get("conf") or "?",
                            float(r.get("points") or RK.DEFAULT),
                        )
                        if (r.get("type") or "").lower().startswith("club"):
                            clb.append(e)
                        else:
                            nat.append(e)
                self.book = RK.Book(nat, clb)
            else:
                self.book = RK.Book.load(path)
            self.book.save(self.path)
            self._refresh()
        except Exception as e:
            from PySide6.QtWidgets import QMessageBox

            QMessageBox.warning(self, _("Rankings"), str(e))

    def export_base(self):
        path, _f = QFileDialog.getSaveFileName(
            self,
            _("Export the ranking base"),
            "rankings.json",
            _("Ranking files (*.json)"),
        )
        if path:
            self.book.save(path)
