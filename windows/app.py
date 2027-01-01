# -*- coding: utf-8 -*-
"""ImageToSecurePDF desktop front-end.

This is the Windows/Linux front-end.  The conversion itself is always done by
the shared Go helper, so the same settings and output are used by the native
macOS app.  PySide6 is only a small UI dependency and can be bundled with
PyInstaller for a single Windows executable.
"""
from __future__ import annotations

import os
import json
import shutil
import sys
import tempfile
from pathlib import Path

from PySide6.QtCore import QSettings, Qt, QObject, Signal, QUrl
from PySide6.QtGui import QAction, QDesktopServices, QPixmap
from PySide6.QtWidgets import (
    QApplication, QCheckBox, QComboBox, QDoubleSpinBox, QFileDialog, QFormLayout,
    QGroupBox, QHBoxLayout, QLabel, QLineEdit, QListWidget, QListWidgetItem,
    QMainWindow, QMenu, QMessageBox, QPlainTextEdit, QProgressBar, QPushButton,
    QSpinBox, QSplitter, QVBoxLayout, QWidget,
)

try:
    from .engine_client import EngineClient, resolve_helper
    from . import theme
except ImportError:
    from engine_client import EngineClient, resolve_helper
    import theme


ROOT = Path(__file__).resolve().parents[1]
VERSION = (ROOT / "VERSION").read_text(encoding="utf-8").strip() if (ROOT / "VERSION").exists() else "dev"
APP_NAME = "ImageToSecurePDF"


def load_messages() -> dict:
    candidates = [ROOT / "shared" / "messages.json"]
    if getattr(sys, "_MEIPASS", None):
        candidates.insert(0, Path(sys._MEIPASS) / "shared" / "messages.json")
    for path in candidates:
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
    return {}

ZH = {
    "ready": "准备就绪", "source": "图片来源", "choose_folder": "选择文件夹…",
    "choose_archive": "选择压缩包…", "choose_image": "选择图片…", "read": "读取图片清单",
    "archive_pass": "压缩包密码", "output": "输出 PDF", "choose_output": "保存位置…",
    "pdf_pass": "PDF 打开密码", "owner_pass": "所有者密码", "password_hint": "打开密码留空且权限完全允许时输出明文 PDF",
    "compression": "压缩与页面", "mode": "压缩模式", "preset": "预设", "target": "目标体积",
    "max_edge": "图像长边", "quality": "JPEG 画质", "page_mode": "页面模式", "paper": "纸张",
    "dpi_source": "DPI 来源", "auto_dpi": "读取元数据", "fixed_dpi": "固定 DPI", "margin": "页边距 mm",
    "bookmarks": "按文件名生成书签", "allow_print": "允许打印", "allow_copy": "允许复制",
    "allow_modify": "允许修改", "allow_annotate": "允许注释", "report": "失败时写诊断报告",
    "images": "图片清单（拖拽可调整 PDF 页序）", "preview": "预览", "no_preview": "选择一张图片查看预览",
    "generate": "生成 PDF", "cancel": "取消", "clear": "清空", "remove": "移除选中",
    "up": "上移", "down": "下移", "top": "置顶", "bottom": "置底", "reverse": "倒序",
    "logs": "引擎日志", "count": "共 {0} 张图片", "list_ok": "已读取 {0} 张图片",
    "done": "完成：{0} 页 · {1}", "failed": "失败（退出码 {0}）", "missing": "请先选择来源和输出文件",
    "plain": "明文", "encrypted": "已加密", "folder": "文件夹", "archive": "压缩包",
    "single": "单张图片", "fit": "按图像比例（无白边）", "image": "按图片 DPI", "paper_mode": "统一纸张",
    "lossless": "JPEG 直通（满足限制时不重编码）", "target_mb": "目标体积", "screen": "屏幕", "balanced": "均衡",
    "print": "印刷", "small": "极限压缩", "language": "语言", "theme": "外观", "light": "浅色",
    "dark": "深色", "auto": "跟随系统", "about": "关于", "about_text": "统一 Go 引擎 · 完全离线 · MIT 许可",
    "helper_missing": "找不到 imgtopdf-helper。请先构建 engine，或设置 IMGTOPDF_HELPER。",
    "select_input": "选择图片文件夹或压缩包", "select_archive": "选择压缩包",
    "select_image": "选择图片", "select_output": "保存 PDF", "path": "路径",
}
EN = {
    "ready": "Ready", "source": "Source", "choose_folder": "Folder…", "choose_archive": "Archive…",
    "choose_image": "Image…", "read": "Read image list", "archive_pass": "Archive password",
    "output": "Output PDF", "choose_output": "Choose…", "pdf_pass": "PDF open password",
    "owner_pass": "Owner password", "password_hint": "Blank with all permissions creates an unencrypted PDF",
    "compression": "Compression and page", "mode": "Mode", "preset": "Preset", "target": "Target size",
    "max_edge": "Image long edge", "quality": "JPEG quality", "page_mode": "Page mode", "paper": "Paper",
    "dpi_source": "DPI source", "auto_dpi": "Read metadata", "fixed_dpi": "Fixed DPI", "margin": "Margin mm",
    "bookmarks": "Create filename bookmarks", "allow_print": "Allow printing", "allow_copy": "Allow copying",
    "allow_modify": "Allow modification", "allow_annotate": "Allow annotations", "report": "Write diagnostic report",
    "images": "Images (drag to change PDF page order)", "preview": "Preview", "no_preview": "Select an image to preview",
    "generate": "Generate PDF", "cancel": "Cancel", "clear": "Clear", "remove": "Remove selected",
    "up": "Up", "down": "Down", "top": "Top", "bottom": "End", "reverse": "Reverse",
    "logs": "Engine log", "count": "{0} images", "list_ok": "Read {0} images", "done": "Done: {0} pages · {1}",
    "failed": "Failed (exit code {0})", "missing": "Choose a source and output file first", "plain": "Plain",
    "encrypted": "Encrypted", "folder": "Folder", "archive": "Archive", "single": "Single image",
    "fit": "Fit image (no white border)", "image": "Use image DPI", "paper_mode": "Uniform paper",
    "lossless": "JPEG direct (when limits allow)", "target_mb": "Target size", "screen": "Screen", "balanced": "Balanced",
    "print": "Print", "small": "Small", "language": "Language", "theme": "Appearance", "light": "Light",
    "dark": "Dark", "auto": "System", "about": "About", "about_text": "Shared Go engine · offline · MIT license",
    "helper_missing": "imgtopdf-helper is missing. Build engine or set IMGTOPDF_HELPER.",
    "select_input": "Choose an image folder or archive", "select_archive": "Choose archive",
    "select_image": "Choose image", "select_output": "Save PDF", "path": "Path",
}


class DropList(QListWidget):
    orderChanged = Signal()
    sourceDropped = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAcceptDrops(True)
        self.setDragDropMode(QListWidget.DragDropMode.InternalMove)
        self.setSelectionMode(QListWidget.SelectionMode.ExtendedSelection)
        self.setAlternatingRowColors(True)

    def dropEvent(self, event):
        urls = event.mimeData().urls()
        if urls and event.source() is not self:
            self.sourceDropped.emit(urls[0].toLocalFile())
            event.acceptProposedAction()
            return
        super().dropEvent(event)
        self.orderChanged.emit()


class SignalBridge(QObject):
    event = Signal(object)
    finished = Signal(int)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.settings = QSettings("BorisKP", APP_NAME)
        self.lang = self.settings.value("language", "zh")
        if self.lang not in ("zh", "en"):
            self.lang = "zh"
        self.source_path = ""
        self.source_kind = ""
        self.items: list[dict] = []
        self.messages = load_messages()
        self.job_kind = ""
        self.preview_dir = Path(tempfile.mkdtemp(prefix="imagetoSecurePDF-"))
        self.bridge = SignalBridge()
        self.client = EngineClient(None, self.bridge.event.emit, self.bridge.finished.emit)
        self.bridge.event.connect(self.on_event)
        self.bridge.finished.connect(self.on_finished)
        self.build_ui()
        self.apply_preferences()

    def tr(self, key: str) -> str:
        return (EN if self.lang == "en" else ZH).get(key, key)

    def event_text(self, event: dict) -> str:
        key = event.get("key")
        if key:
            lang = "en" if self.lang == "en" else "zh"
            entry = self.messages.get(key, {}) if isinstance(self.messages, dict) else {}
            text = entry.get(lang) if isinstance(entry, dict) else None
            if text:
                for i, value in enumerate(event.get("args", [])):
                    text = text.replace("{" + str(i) + "}", str(value))
                return text
        return str(event.get("message") or key or "")

    def build_ui(self):
        self.resize(1120, 820)
        self.setMinimumSize(900, 650)
        self.setAcceptDrops(True)
        self.build_menu()

        central = QWidget()
        root = QVBoxLayout(central)
        root.setContentsMargins(12, 10, 12, 10)
        self.setCentralWidget(central)

        self._buttons = {}
        source_box = QGroupBox()
        source_form = QFormLayout(source_box)
        source_row = QHBoxLayout()
        self.source = QLineEdit()
        self.source.textChanged.connect(lambda value: setattr(self, "source_path", value.strip()))
        self.source.setPlaceholderText(self.tr("select_input"))
        source_row.addWidget(self.source, 1)
        for text, slot in (("choose_folder", self.choose_folder), ("choose_archive", self.choose_archive), ("choose_image", self.choose_image)):
            button = QPushButton(self.tr(text))
            self._buttons[text] = button
            button.clicked.connect(slot)
            source_row.addWidget(button)
        source_form.addRow(self.tr("source"), source_row)
        pass_row = QHBoxLayout()
        self.archive_pass = QLineEdit()
        self.archive_pass.setEchoMode(QLineEdit.EchoMode.Password)
        self.archive_pass.setPlaceholderText(self.tr("archive_pass"))
        pass_row.addWidget(self.archive_pass, 1)
        read_btn = QPushButton(self.tr("read"))
        self._buttons["read"] = read_btn
        read_btn.clicked.connect(self.load_list)
        pass_row.addWidget(read_btn)
        source_form.addRow(self.tr("archive_pass"), pass_row)

        output_box = QGroupBox()
        output_form = QFormLayout(output_box)
        output_row = QHBoxLayout()
        self.output = QLineEdit()
        output_row.addWidget(self.output, 1)
        choose_out = QPushButton(self.tr("choose_output"))
        self._buttons["choose_output"] = choose_out
        choose_out.clicked.connect(self.choose_output)
        output_row.addWidget(choose_out)
        output_form.addRow(self.tr("output"), output_row)
        password_row = QHBoxLayout()
        self.pdf_pass = QLineEdit()
        self.pdf_pass.setEchoMode(QLineEdit.EchoMode.Password)
        self.owner_pass = QLineEdit()
        self.owner_pass.setEchoMode(QLineEdit.EchoMode.Password)
        password_row.addWidget(self.pdf_pass)
        password_row.addWidget(self.owner_pass)
        output_form.addRow(self.tr("pdf_pass"), password_row)

        options_box = QGroupBox()
        options_form = QFormLayout(options_box)
        self.mode = QComboBox(); self.mode.addItems(["target-mb", "preset", "lossless"])
        self.preset = QComboBox(); self.preset.addItems(["screen", "balanced", "print", "small"])
        self.target = QSpinBox(); self.target.setRange(1, 500); self.target.setValue(20); self.target.setSuffix(" MB")
        self.edge = QSpinBox(); self.edge.setRange(400, 6000); self.edge.setValue(1600); self.edge.setSuffix(" px")
        self.quality = QSpinBox(); self.quality.setRange(25, 95); self.quality.setValue(82)
        self.page_mode = QComboBox(); self.page_mode.addItems(["image", "fit", "paper"])
        self.paper = QComboBox(); self.paper.addItems(["A4", "A3", "A5", "B5", "Letter", "Legal"])
        self.dpi_source = QComboBox(); self.dpi_source.addItems(["auto", "fixed"])
        self.fixed_dpi = QDoubleSpinBox(); self.fixed_dpi.setRange(36, 1200); self.fixed_dpi.setValue(150); self.fixed_dpi.setSuffix(" dpi")
        self.margin = QDoubleSpinBox(); self.margin.setRange(0, 50); self.margin.setValue(0); self.margin.setSuffix(" mm")
        for label, widget in (("mode", self.mode), ("preset", self.preset), ("target", self.target), ("max_edge", self.edge), ("quality", self.quality), ("page_mode", self.page_mode), ("paper", self.paper), ("dpi_source", self.dpi_source), ("fixed_dpi", self.fixed_dpi), ("margin", self.margin)):
            options_form.addRow(self.tr(label), widget)
        checks = QHBoxLayout()
        self.bookmarks = QCheckBox(self.tr("bookmarks")); self.bookmarks.setChecked(True)
        self.allow_print = QCheckBox(self.tr("allow_print")); self.allow_print.setChecked(True)
        self.allow_copy = QCheckBox(self.tr("allow_copy")); self.allow_copy.setChecked(True)
        self.allow_modify = QCheckBox(self.tr("allow_modify")); self.allow_modify.setChecked(True)
        self.allow_annotate = QCheckBox(self.tr("allow_annotate")); self.allow_annotate.setChecked(True)
        self.report = QCheckBox(self.tr("report")); self.report.setChecked(True)
        for w in (self.bookmarks, self.allow_print, self.allow_copy, self.allow_modify, self.allow_annotate, self.report):
            checks.addWidget(w)
        checks.addStretch(1)
        options_form.addRow("", checks)

        top = QHBoxLayout()
        top.addWidget(source_box, 3); top.addWidget(output_box, 2); top.addWidget(options_box, 3)
        root.addLayout(top)

        split = QSplitter(Qt.Orientation.Horizontal)
        left = QWidget(); left_lay = QVBoxLayout(left); left_lay.setContentsMargins(0, 0, 6, 0)
        left_lay.addWidget(QLabel(self.tr("images")))
        self.list = DropList()
        self.list.currentRowChanged.connect(self.preview_selected)
        self.list.orderChanged.connect(self.order_changed)
        self.list.sourceDropped.connect(self.set_source)
        left_lay.addWidget(self.list, 1)
        actions = QHBoxLayout()
        for text, slot in (("top", lambda: self.move_selected(-9999)), ("up", lambda: self.move_selected(-1)), ("down", lambda: self.move_selected(1)), ("bottom", lambda: self.move_selected(9999)), ("reverse", self.reverse), ("remove", self.remove_selected), ("clear", self.clear_list)):
            b = QPushButton(self.tr(text)); self._buttons[text] = b; b.clicked.connect(slot); actions.addWidget(b)
        left_lay.addLayout(actions)
        split.addWidget(left)

        right = QWidget(); right_lay = QVBoxLayout(right); right_lay.setContentsMargins(6, 0, 0, 0)
        right_lay.addWidget(QLabel(self.tr("preview")))
        self.preview = QLabel(self.tr("no_preview")); self.preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview.setMinimumSize(300, 260); self.preview.setStyleSheet("border: 1px solid palette(mid); border-radius: 8px;")
        right_lay.addWidget(self.preview, 1)
        self.details = QLabel(); self.details.setWordWrap(True); right_lay.addWidget(self.details)
        split.addWidget(right)
        split.setStretchFactor(0, 3); split.setStretchFactor(1, 2)
        root.addWidget(split, 1)

        bottom = QHBoxLayout()
        self.generate = QPushButton(self.tr("generate")); self.generate.setObjectName("primary"); self.generate.clicked.connect(self.build)
        self.cancel = QPushButton(self.tr("cancel")); self.cancel.setEnabled(False); self.cancel.clicked.connect(self.client.cancel)
        self.progress = QProgressBar(); self.progress.setRange(0, 100); self.progress.setValue(0)
        self.status = QLabel(self.tr("ready"))
        bottom.addWidget(self.generate); bottom.addWidget(self.cancel); bottom.addWidget(self.progress, 1); bottom.addWidget(self.status)
        root.addLayout(bottom)
        root.addWidget(QLabel(self.tr("logs")))
        self.logs = QPlainTextEdit(); self.logs.setReadOnly(True); self.logs.setMaximumHeight(120); root.addWidget(self.logs)
        self.retranslate()

    def build_menu(self):
        self._menu_actions = []
        file_menu = self.menuBar().addMenu("File")
        for key, slot in (("choose_folder", self.choose_folder), ("choose_archive", self.choose_archive), ("generate", self.build)):
            action = self.action(self.tr(key), slot); self._menu_actions.append((action, key)); file_menu.addAction(action)
        file_menu.addSeparator(); file_menu.addAction(self.action("Exit", self.close))
        view = self.menuBar().addMenu(self.tr("theme"))
        for mode in ("auto", "light", "dark"):
            view.addAction(self.action(self.tr(mode), lambda checked=False, m=mode: self.set_theme(m)))
        lang = self.menuBar().addMenu(self.tr("language"))
        lang.addAction(self.action("中文", lambda: self.set_language("zh")))
        lang.addAction(self.action("English", lambda: self.set_language("en")))
        help_menu = self.menuBar().addMenu("Help")
        help_menu.addAction(self.action(self.tr("about"), self.about))

    def action(self, text, slot):
        a = QAction(text, self); a.triggered.connect(slot); return a

    def apply_preferences(self):
        theme.set_theme(self.settings.value("theme", "auto"), notify=False)
        theme.apply()
        self.setWindowTitle(f"{APP_NAME}  v{VERSION}")

    def set_theme(self, mode):
        theme.set_theme(mode); self.settings.setValue("theme", mode)

    def set_language(self, lang):
        self.lang = lang; self.settings.setValue("language", lang); self.retranslate()

    def retranslate(self):
        self.setWindowTitle(f"{APP_NAME}  v{VERSION}")
        # The form is intentionally rebuilt only for labels.  Input values and
        # the current image list remain untouched when language changes.
        for box, title in ((self.findChildren(QGroupBox)[0], "source"), (self.findChildren(QGroupBox)[1], "output"), (self.findChildren(QGroupBox)[2], "compression")):
            box.setTitle(self.tr(title))
        self.source.setPlaceholderText(self.tr("select_input")); self.archive_pass.setPlaceholderText(self.tr("archive_pass"))
        for key, button in self._buttons.items(): button.setText(self.tr(key))
        for action, key in self._menu_actions: action.setText(self.tr(key))
        self.bookmarks.setText(self.tr("bookmarks")); self.allow_print.setText(self.tr("allow_print")); self.allow_copy.setText(self.tr("allow_copy")); self.allow_modify.setText(self.tr("allow_modify")); self.allow_annotate.setText(self.tr("allow_annotate")); self.report.setText(self.tr("report"))
        self.status.setText(self.tr("ready") if not self.client.is_running() else self.status.text())

    def set_source(self, path: str):
        if not path: return
        self.source_path = path; self.source.setText(path); self.items.clear(); self.items = []
        self.list.clear(); self.preview.clear(); self.preview.setText(self.tr("no_preview")); self.details.clear()
        suffix = Path(path).suffix.lower()
        self.source_kind = self.tr("folder") if Path(path).is_dir() else (self.tr("single") if suffix in {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".tif", ".tiff", ".webp"} else self.tr("archive"))
        base = Path(path).stem
        self.output.setText(str(Path(path).with_name(base + "_secure.pdf")))

    def choose_folder(self):
        path = QFileDialog.getExistingDirectory(self, self.tr("choose_folder"))
        if path: self.set_source(path)

    def choose_archive(self):
        path, _ = QFileDialog.getOpenFileName(self, self.tr("select_archive"), "", "Archives (*.zip *.7z *.rar);;All files (*.*)")
        if path: self.set_source(path)

    def choose_image(self):
        path, _ = QFileDialog.getOpenFileName(self, self.tr("select_image"), "", "Images (*.jpg *.jpeg *.jfif *.png *.gif *.bmp *.tif *.tiff *.webp);;All files (*.*)")
        if path: self.set_source(path)

    def choose_output(self):
        path, _ = QFileDialog.getSaveFileName(self, self.tr("select_output"), self.output.text() or "output.pdf", "PDF (*.pdf)")
        if path: self.output.setText(path)

    def load_list(self):
        if not self.source_path:
            self.status.setText(self.tr("missing")); return
        if self.client.is_running(): return
        self.logs.appendPlainText("Reading image list…")
        self.job_kind = "list"
        try: self.client.run(["list", "--src", self.source_path, "--archive-pass-stdin"], {"archivePass": self.archive_pass.text()})
        except (OSError, RuntimeError) as exc: self.show_error(str(exc))

    def build_args(self):
        out = self.output.text().strip()
        if not self.source_path or not out or not self.items:
            self.status.setText(self.tr("missing")); return None
        args = ["build", "--src", self.source_path, "--secrets-stdin", "--out", out, "--target-mb", str(self.target.value()), "--max-edge", str(self.edge.value()), "--quality", str(self.quality.value()), "--compression-mode", self.mode.currentText(), "--preset", self.preset.currentText(), "--page", self.page_mode.currentText(), "--paper", self.paper.currentText(), "--dpi-source", self.dpi_source.currentText(), "--fixed-dpi", str(self.fixed_dpi.value()), f"--bookmarks={str(self.bookmarks.isChecked()).lower()}", f"--allow-print={str(self.allow_print.isChecked()).lower()}", f"--allow-copy={str(self.allow_copy.isChecked()).lower()}", f"--allow-modify={str(self.allow_modify.isChecked()).lower()}", f"--allow-annotate={str(self.allow_annotate.isChecked()).lower()}", "--lang", self.lang, "--order", ",".join(str(x["index"]) for x in self.items)]
        if self.report.isChecked():
            args += ["--error-log", str(Path(out).with_name(Path(out).stem + ("_error_report.log" if self.lang == "en" else "_错误报告.log")))]
        return args

    def build(self):
        if self.client.is_running(): return
        args = self.build_args()
        if not args: return
        self.job_kind = "build"; self.progress.setValue(0); self.generate.setEnabled(False); self.cancel.setEnabled(True); self.logs.appendPlainText("Starting build…")
        try: self.client.run(args, {"archivePass": self.archive_pass.text(), "pdfPass": self.pdf_pass.text(), "ownerPass": self.owner_pass.text()})
        except (OSError, RuntimeError) as exc: self.on_finished(1); self.show_error(str(exc))

    def order_changed(self):
        self.items = [self.items[int(self.list.item(i).data(Qt.ItemDataRole.UserRole))] for i in range(self.list.count())]
        # Above mapping uses the original row index stored on each item.  After
        # a reorder, refresh the role so future reorders stay deterministic.
        for i in range(self.list.count()): self.list.item(i).setData(Qt.ItemDataRole.UserRole, i)

    def move_selected(self, delta):
        row = self.list.currentRow()
        if row < 0: return
        target = 0 if delta < -1 else self.list.count() - 1 if delta > 1 else row + delta
        if target == row or target < 0 or target >= self.list.count(): return
        item = self.list.takeItem(row); self.list.insertItem(target, item); self.list.setCurrentRow(target); self.order_changed()

    def reverse(self):
        rows = [self.list.takeItem(self.list.count() - 1 - i) for i in range(self.list.count())]
        for item in rows:
            self.list.addItem(item)
        if rows:
            self.list.setCurrentRow(0)
        self.order_changed()

    def remove_selected(self):
        for item in self.list.selectedItems(): self.list.takeItem(self.list.row(item))
        self.order_changed()

    def clear_list(self): self.list.clear(); self.items = []

    def preview_selected(self, row):
        if row < 0 or row >= len(self.items) or self.client.is_running(): return
        self.job_kind = "thumb"; out = self.preview_dir / f"preview-{row}.jpg"
        try: self.client.run(["thumb", "--src", self.source_path, "--archive-pass-stdin", "--index", str(self.items[row]["index"]), "--out", str(out), "--max-edge", "1200"], {"archivePass": self.archive_pass.text()})
        except (OSError, RuntimeError): pass

    def on_event(self, event):
        kind = event.get("type")
        if kind == "list":
            self.items = list(event.get("items", [])); self.list.clear()
            for item in self.items:
                row = QListWidgetItem(f"{item['index'] + 1:>4}  {item['name']}    {item.get('sizeText', '')}")
                row.setData(Qt.ItemDataRole.UserRole, self.list.count()); self.list.addItem(row)
            self.status.setText(self.tr("list_ok").format(len(self.items))); self.logs.appendPlainText(self.status.text())
        elif kind == "progress":
            self.progress.setValue(int(event.get("percent", 0))); self.status.setText(self.event_text(event))
        elif kind == "log":
            self.logs.appendPlainText(self.event_text(event))
        elif kind == "thumb":
            pix = QPixmap(event.get("file", ""))
            if not pix.isNull(): self.preview.setPixmap(pix.scaled(self.preview.size(), Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
            row = self.list.currentRow()
            if 0 <= row < len(self.items): self.details.setText(f"{self.items[row]['name']}\n{self.items[row].get('path', '')}\n{event.get('width', 0)} × {event.get('height', 0)}")
        elif kind == "result":
            self.progress.setValue(100); self.status.setText(self.tr("done").format(event.get("pages", 0), event.get("sizeText", "")))
        elif kind == "error":
            message = self.event_text(event) or "Unknown error"; self.status.setText(message); self.logs.appendPlainText("Error: " + message)

    def on_finished(self, code):
        if self.job_kind == "build" and code != 0: self.status.setText(self.tr("failed").format(code))
        self.generate.setEnabled(True); self.cancel.setEnabled(False)

    def show_error(self, text): QMessageBox.critical(self, APP_NAME, text)

    def about(self): QMessageBox.about(self, f"{APP_NAME} v{VERSION}", f"{APP_NAME} v{VERSION}\n\n{self.tr('about_text')}\n\n{resolve_helper(None)}")

    def closeEvent(self, event):
        if self.client.is_running(): self.client.terminate()
        shutil.rmtree(self.preview_dir, ignore_errors=True)
        event.accept()


def main():
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME); app.setOrganizationName("BorisKP")
    window = MainWindow(); window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
