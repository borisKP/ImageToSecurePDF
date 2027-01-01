# -*- coding: utf-8 -*-
"""Windows and Linux desktop front-end for ImageToSecurePDF.

The PDF engine is shared with the native macOS application.  This front-end
keeps the same user-facing workflow while using only PySide6 and the Go
helper, so the portable Windows and Linux builds stay small and offline.
"""
from __future__ import annotations

import copy
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from PySide6.QtCore import QByteArray, QItemSelectionModel, QSettings, Qt, QObject, QTimer, Signal, QUrl
from PySide6.QtGui import QAction, QDesktopServices, QIcon, QPixmap
from PySide6.QtWidgets import (
    QAbstractItemView, QApplication, QCheckBox, QComboBox, QDialog,
    QDialogButtonBox, QFileDialog, QFormLayout, QFrame, QGridLayout,
    QGroupBox, QHBoxLayout, QHeaderView, QLabel, QLayout, QLineEdit, QListWidget,
    QListWidgetItem, QMainWindow, QMessageBox, QPlainTextEdit, QProgressBar,
    QPushButton, QSlider, QSpinBox, QDoubleSpinBox, QSplitter, QTableWidget,
    QTableWidgetItem, QVBoxLayout, QWidget,
)

try:
    from .engine_client import EngineClient, resolve_helper
    from . import theme
except ImportError:
    from engine_client import EngineClient, resolve_helper
    import theme


SOURCE_ROOT = Path(__file__).resolve().parents[1]
APP_ID = "ImageToSecurePDF"


def _resource_path(relative: str) -> Path:
    frozen = getattr(sys, "_MEIPASS", None)
    if frozen:
        candidate = Path(frozen) / relative
        if candidate.exists():
            return candidate
    return SOURCE_ROOT / relative


def _read_version() -> str:
    candidates = []
    frozen = getattr(sys, "_MEIPASS", None)
    if frozen:
        candidates.append(Path(frozen) / "VERSION")
    candidates.extend((SOURCE_ROOT / "VERSION", Path(sys.executable).resolve().parent / "VERSION"))
    for path in candidates:
        try:
            value = path.read_text(encoding="utf-8").strip()
            if value:
                return value
        except OSError:
            continue
    return "dev"


VERSION = _read_version()


ZH = {
    "app_title": "图片合集转加密 PDF", "step_source": "① 来源 →", "step_preview": "② 排序与预览 →", "step_output": "③ 安全输出",
    "source": "图片来源", "source_placeholder": "点「添加压缩包」或「添加文件夹」", "add_archive": "添加压缩包", "add_folder": "添加文件夹", "choose_image": "选择图片…", "read": "读取图片清单",
    "archive_pass": "压缩包密码", "show": "显示", "archive_hint": "密码只在本机使用，不会保存。支持 ZIP、7z、RAR 和 RAR5。", "list": "图片清单 · 勾选并拖拽排序", "list_custom": "图片清单 · 已自定义页序",
    "col_no": "#", "col_name": "文件名", "col_path": "路径", "col_size": "原图大小", "top": "顶", "up": "上移", "down": "下移", "bottom": "底", "reverse": "倒序", "restore": "恢复默认", "remove": "移除", "clear": "清空",
    "preview": "图片预览与位置信息", "preview_toggle": "显示图片预览", "rotate_left": "左转", "rotate_right": "右转", "mirror_h": "水平", "mirror_v": "垂直", "no_preview": "选择一张图片查看预览", "preview_off": "图片预览已关闭\n\n不解码图片，也不在磁盘生成临时预览文件。\n位置信息仍可在下方查看。", "prev": "← 上一张", "next": "下一张 →", "copy": "复制路径", "reveal": "在文件夹中显示",
    "pdf_security": "PDF 安全", "pdf_password": "打开密码", "pdf_confirm": "确认密码", "permission": "权限限制", "read_only": "仅允许阅读（禁止打印、复制和编辑）", "read_print": "允许阅读和打印", "allow_all": "完全允许", "password_hint": "留空且权限完全允许时输出明文 PDF",
    "compression": "压缩策略", "compression_mode": "压缩模式", "mode_target": "目标体积", "mode_preset": "预设", "mode_lossless": "JPEG 直通", "preset": "预设档位", "preset_screen": "屏幕", "preset_balanced": "均衡", "preset_print": "印刷", "preset_small": "极限压缩", "mobile": "手机阅读尺寸", "compact": "压缩尺寸", "target": "目标体积", "edge": "长边", "quality": "画质", "page": "页面", "page_image": "原图比例", "page_fit": "按原图比例适配", "page_paper": "统一纸张", "paper": "纸张",
    "output": "输出文件", "output_path": "输出路径", "choose_output": "浏览…", "report": "有警告或失败时写诊断报告", "advanced": "高级设置…", "custom_permissions": "使用自定义权限",
    "generate": "开始生成 PDF", "cancel": "取消", "show_result": "打开预览", "reveal_result": "显示成品", "queue": "任务队列", "add_queue": "加入队列", "logs": "引擎日志",
    "ready": "准备就绪", "reading": "正在读取图片清单…", "generating": "正在生成…", "list_ok": "已读取 {0} 张图片", "done": "完成：{0} 页 · {1} · 耗时 {2}", "failed": "失败（退出码 {0}）", "cancelled": "已取消", "missing": "请先选择来源、读取清单并填写输出文件", "busy": "当前任务仍在运行，请稍候", "password_mismatch": "两次输入的 PDF 密码不一致", "invalid_target": "目标体积必须在 1–500 MB 之间", "invalid_edge": "长边必须在 400–6000 px 之间", "invalid_quality": "画质必须在 25–95 之间", "selected": "已选择 {0} 张图片", "out_suffix": "_压缩加密", "err.outIsDir": "输出路径是文件夹，请选择一个 PDF 文件名", "about": "关于", "about_text": "统一 Go 引擎 · 完全离线 · MIT 许可", "language": "语言", "theme": "外观", "auto": "跟随系统", "light": "浅色", "dark": "深色", "zh": "中文", "en": "English", "exit": "退出", "file": "文件", "view": "显示", "help": "帮助", "about_title": "关于 ImageToSecurePDF", "stop_requested": "正在取消…", "advanced_title": "高级设置", "owner_pass": "所有者密码", "bookmarks": "按文件名生成书签", "allow_print": "允许打印", "allow_copy": "允许复制", "allow_modify": "允许修改", "allow_annotate": "允许注释", "dpi_source": "DPI 来源", "auto_dpi": "读取元数据", "fixed_dpi": "固定 DPI", "margin": "页边距 mm", "restore_layout": "重置布局", "log_report": "已生成诊断报告：{0}", "error_unknown": "未知错误", "error_helper": "找不到共享引擎，请检查安装是否完整。", "source_busy": "当前任务运行中，无法更换来源", "queue_empty": "任务队列为空", "queue_added": "已加入任务队列：{0}", "queue_running": "队列正在运行", "queue_start": "开始队列", "queue_clear": "清空已完成", "queue_remove": "移除选中", "queue_waiting": "等待中", "queue_done": "完成", "queue_failed": "失败", "queue_cancelled": "已取消", "queue_dialog": "任务队列", "path": "路径", "archive": "压缩包", "folder": "文件夹", "image": "单张图片", "source_location": "来源位置", "dimensions": "原始尺寸", "manual_rotation": "手动旋转 {0}°", "exif_rotation": "EXIF 方向已自动转正（{0}）", "default_title": "图片合集",
    "quality_poor": "较差", "quality_fair": "一般", "quality_medium": "中等", "quality_good": "良好", "quality_fine": "优良", "quality_best": "极佳", "selected_item": "第 {0} / {1} 张 · {2}",
}
EN = {
    "app_title": "Images to Encrypted PDF", "step_source": "① Source →", "step_preview": "② Sort & Preview →", "step_output": "③ Secure Output",
    "source": "Source", "source_placeholder": "Use “Add Archive” or “Add Folder”", "add_archive": "Add Archive", "add_folder": "Add Folder", "choose_image": "Image…", "read": "Read Image List",
    "archive_pass": "Archive password", "show": "Show", "archive_hint": "The password stays local and is never saved. ZIP, 7z, RAR and RAR5 are supported.", "list": "Images · tick and drag to order", "list_custom": "Images · custom page order",
    "col_no": "#", "col_name": "File", "col_path": "Path", "col_size": "Original size", "top": "Top", "up": "Up", "down": "Down", "bottom": "End", "reverse": "Reverse", "restore": "Restore", "remove": "Remove", "clear": "Clear",
    "preview": "Preview & location", "preview_toggle": "Show preview", "rotate_left": "Rotate L", "rotate_right": "Rotate R", "mirror_h": "Mirror H", "mirror_v": "Mirror V", "no_preview": "Select an image to preview", "preview_off": "Image preview is off\n\nNo image is decoded and no temporary preview file is written.\nLocation information remains available below.", "prev": "← Prev", "next": "Next →", "copy": "Copy path", "reveal": "Reveal",
    "pdf_security": "PDF Security", "pdf_password": "Open password", "pdf_confirm": "Confirm password", "permission": "Permissions", "read_only": "Read only (no print, copy or edit)", "read_print": "Read and print", "allow_all": "Allow all", "password_hint": "Blank with all permissions creates a plain PDF",
    "compression": "Compression", "compression_mode": "Compression mode", "mode_target": "Target size", "mode_preset": "Preset", "mode_lossless": "JPEG direct", "preset": "Preset", "preset_screen": "Screen", "preset_balanced": "Balanced", "preset_print": "Print", "preset_small": "Extreme", "mobile": "Phone reading size", "compact": "Compact size", "target": "Target", "edge": "Edge", "quality": "Quality", "page": "Page", "page_image": "Original ratio", "page_fit": "Fit original ratio", "page_paper": "Fixed paper", "paper": "Paper",
    "output": "Output File", "output_path": "Path", "choose_output": "Browse…", "report": "Write a diagnostic report on warning or failure", "advanced": "Advanced…", "custom_permissions": "Use custom permissions",
    "generate": "Generate PDF", "cancel": "Cancel", "show_result": "Open preview", "reveal_result": "Show result", "queue": "Task queue", "add_queue": "Add to queue", "logs": "Engine log",
    "ready": "Ready", "reading": "Reading image list…", "generating": "Generating…", "list_ok": "Read {0} images", "done": "Done: {0} pages · {1} · {2}", "failed": "Failed (exit code {0})", "cancelled": "Cancelled", "missing": "Choose a source, read the list and set an output file first", "busy": "A task is still running. Please wait", "password_mismatch": "The two PDF passwords do not match", "invalid_target": "Target size must be between 1 and 500 MB", "invalid_edge": "Long edge must be between 400 and 6000 px", "invalid_quality": "Quality must be between 25 and 95", "selected": "{0} images selected", "out_suffix": "_encrypted", "err.outIsDir": "The output path is a folder; choose a PDF file name", "about": "About", "about_text": "Shared Go engine · offline · MIT license", "language": "Language", "theme": "Appearance", "auto": "System", "light": "Light", "dark": "Dark", "zh": "中文", "en": "English", "exit": "Exit", "file": "File", "view": "View", "help": "Help", "about_title": "About ImageToSecurePDF", "stop_requested": "Cancelling…", "advanced_title": "Advanced settings", "owner_pass": "Owner password", "bookmarks": "Create filename bookmarks", "allow_print": "Allow printing", "allow_copy": "Allow copying", "allow_modify": "Allow modification", "allow_annotate": "Allow annotations", "dpi_source": "DPI source", "auto_dpi": "Read metadata", "fixed_dpi": "Fixed DPI", "margin": "Margin mm", "restore_layout": "Reset layout", "log_report": "Diagnostic report written: {0}", "error_unknown": "Unknown error", "error_helper": "The shared engine is missing. Check that the installation is complete.", "source_busy": "A task is running. The source cannot be changed", "queue_empty": "The task queue is empty", "queue_added": "Added to queue: {0}", "queue_running": "Queue is running", "queue_start": "Start queue", "queue_clear": "Clear finished", "queue_remove": "Remove selected", "queue_waiting": "Waiting", "queue_done": "Done", "queue_failed": "Failed", "queue_cancelled": "Cancelled", "queue_dialog": "Task queue", "path": "Path", "archive": "Archive", "folder": "Folder", "image": "Single image", "source_location": "Location", "dimensions": "Original size", "manual_rotation": "Manual rotation {0}°", "exif_rotation": "EXIF orientation fixed ({0})", "default_title": "Images", "quality_poor": "Poor", "quality_fair": "Fair", "quality_medium": "Medium", "quality_good": "Good", "quality_fine": "Excellent", "quality_best": "Superb", "selected_item": "{0} / {1} · {2}",
}


def load_messages() -> dict:
    paths = [_resource_path("shared/messages.json")]
    frozen = getattr(sys, "_MEIPASS", None)
    if frozen:
        paths.insert(0, Path(frozen) / "shared" / "messages.json")
    for path in paths:
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
    return {}


class ImageTable(QTableWidget):
    orderChanged = Signal()
    sourceDropped = Signal(str)

    def __init__(self, parent=None):
        super().__init__(0, 4, parent)
        self.setAcceptDrops(True)
        self.setDragEnabled(True)
        self.setDragDropMode(QAbstractItemView.DragDropMode.InternalMove)
        self.setDefaultDropAction(Qt.DropAction.MoveAction)
        self.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.setAlternatingRowColors(True)
        self.setSortingEnabled(False)
        self.verticalHeader().setVisible(False)
        self.horizontalHeader().setStretchLastSection(True)
        self.setWordWrap(False)

    @staticmethod
    def _urls(event):
        return [u.toLocalFile() for u in event.mimeData().urls() if u.isLocalFile()]

    def dragEnterEvent(self, event):
        if self._urls(event):
            event.acceptProposedAction()
            return
        super().dragEnterEvent(event)

    def dragMoveEvent(self, event):
        if self._urls(event):
            event.acceptProposedAction()
            return
        super().dragMoveEvent(event)

    def dropEvent(self, event):
        urls = self._urls(event)
        if urls and event.source() is not self:
            self.sourceDropped.emit(urls[0])
            event.acceptProposedAction()
            return
        super().dropEvent(event)
        self.orderChanged.emit()


class SignalBridge(QObject):
    event = Signal(object)
    finished = Signal(int, int)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.settings = QSettings("BorisKP", APP_ID)
        self.lang = str(self.settings.value("language", "zh"))
        if self.lang not in ("zh", "en"):
            self.lang = "zh"
        self.messages = load_messages()
        self.source_path = ""
        self.source_kind = ""
        self.items: list[dict] = []
        self.original_items: list[dict] = []
        self.preview_dir = Path(tempfile.mkdtemp(prefix="ImageToSecurePDF-"))
        self.preview_enabled = str(self.settings.value("preview", "true")).lower() not in {"false", "0", "no"}
        self.job_kind = ""
        self.active_task_id = None
        self._last_error = ""
        self._cancel_requested = False
        self._thumb_sequence = 0
        self._thumb_request = None
        self._pending_preview_rows: list[int] | None = None
        self._preview_queue: list[int] = []
        self._preview_batch_rows: list[int] = []
        self._preview_cells: dict[int, QLabel] = {}
        self._preview_files: dict[int, str] = {}
        self._auto_output = True
        self.result_path = ""
        self.queue_specs: list[dict] = []
        self.queue_running = False
        self._queue_current = None
        self._build_succeeded = False
        self._labels: dict[str, QLabel] = {}
        self._buttons: dict[str, QPushButton] = {}
        self._menus: dict[str, object] = {}
        self._log_records: list[tuple[str, object]] = []
        self._advanced = {"ownerPass": "", "bookmarks": True, "dpiSource": "auto", "fixedDpi": 150.0, "margin": 0.0, "customPermissions": None}
        self.bridge = SignalBridge()
        self.client = EngineClient(None, self.bridge.event.emit, self.bridge.finished.emit)
        self.bridge.event.connect(self.on_event)
        self.bridge.finished.connect(self.on_finished)
        self.build_ui()
        self.apply_preferences()

    def tr(self, key: str) -> str:
        return (EN if self.lang == "en" else ZH).get(key, key)

    def label(self, key: str) -> QLabel:
        w = QLabel(self.tr(key))
        self._labels[key] = w
        return w

    def button(self, key: str, slot=None) -> QPushButton:
        w = QPushButton(self.tr(key))
        w.setMinimumWidth(0)
        self._buttons[key] = w
        if slot:
            w.clicked.connect(slot)
        return w

    def _make_splitter(self, orientation, name: str) -> QSplitter:
        splitter = QSplitter(orientation)
        splitter.setObjectName(name)
        splitter.setChildrenCollapsible(False)
        splitter.setHandleWidth(8)
        splitter.splitterMoved.connect(lambda *_: self.save_layout())
        return splitter

    def build_ui(self):
        self.setMinimumSize(1180, 780)
        self.resize(1440, 900)
        self.setAcceptDrops(True)
        self._build_menu()
        central = QWidget()
        root = QVBoxLayout(central)
        root.setContentsMargins(12, 8, 12, 10)
        root.setSpacing(8)
        self.setCentralWidget(central)
        root.addWidget(self._build_header())

        self.main_split = self._make_splitter(Qt.Orientation.Vertical, "mainVertical")
        columns = self._make_splitter(Qt.Orientation.Horizontal, "columns")
        left = self._make_splitter(Qt.Orientation.Vertical, "leftColumn")
        right = self._make_splitter(Qt.Orientation.Vertical, "rightColumn")
        self.source_card = self._build_source_card()
        self.list_card = self._build_list_card()
        self.preview_card = self._build_preview_card()
        self.security_card = self._build_security_card()
        self.compression_card = self._build_compression_card()
        self.output_card = self._build_output_card()
        for card in (self.source_card, self.list_card, self.preview_card, self.security_card, self.compression_card, self.output_card):
            card.setMinimumSize(0, 0)
        left.addWidget(self.source_card); left.addWidget(self.list_card)
        right.addWidget(self.security_card); right.addWidget(self.compression_card); right.addWidget(self.output_card)
        columns.addWidget(left); columns.addWidget(self.preview_card); columns.addWidget(right)
        columns.setStretchFactor(0, 3); columns.setStretchFactor(1, 5); columns.setStretchFactor(2, 3)
        left.setStretchFactor(0, 1); left.setStretchFactor(1, 3)
        right.setStretchFactor(0, 1); right.setStretchFactor(1, 2); right.setStretchFactor(2, 2)
        self.main_split.addWidget(columns)
        log_panel = QFrame(); log_panel.setObjectName("logPanel")
        log_layout = QVBoxLayout(log_panel); log_layout.setContentsMargins(0, 0, 0, 0)
        log_layout.addWidget(self.label("logs"))
        self.logs = QPlainTextEdit(); self.logs.setReadOnly(True); self.logs.setMaximumBlockCount(500); self.logs.setMinimumHeight(72)
        log_layout.addWidget(self.logs)
        self.main_split.addWidget(log_panel)
        self.main_split.setStretchFactor(0, 5); self.main_split.setStretchFactor(1, 1)
        root.addWidget(self.main_split, 1)
        root.addWidget(self._build_footer())
        self.retranslate()
        QTimer.singleShot(0, self.restore_layout)

    def _build_header(self):
        header = QFrame(); header.setObjectName("header")
        layout = QHBoxLayout(header); layout.setContentsMargins(4, 2, 4, 2); layout.setSpacing(10)
        icon_path = _resource_path("assets/ImageToSecurePDF.ico")
        self.app_icon = QLabel()
        if icon_path.exists():
            self.app_icon.setPixmap(QPixmap(str(icon_path)).scaled(32, 32, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
        layout.addWidget(self.app_icon)
        self.header_title = QLabel(); self.header_title.setObjectName("appTitle"); layout.addWidget(self.header_title)
        self.version_badge = QLabel(f"v{VERSION}"); self.version_badge.setObjectName("version"); layout.addWidget(self.version_badge)
        layout.addSpacing(12)
        self.step_source = QLabel(); self.step_preview = QLabel(); self.step_output = QLabel()
        for w in (self.step_source, self.step_preview, self.step_output):
            w.setObjectName("step"); layout.addWidget(w)
        layout.addStretch(1)
        self.lang_combo = QComboBox(); self.lang_combo.addItem("", "zh"); self.lang_combo.addItem("", "en"); self.lang_combo.currentIndexChanged.connect(lambda _: self.set_language(self.lang_combo.currentData()))
        self.theme_combo = QComboBox(); self.theme_combo.addItem("", "auto"); self.theme_combo.addItem("", "light"); self.theme_combo.addItem("", "dark"); self.theme_combo.currentIndexChanged.connect(lambda _: self.set_theme(self.theme_combo.currentData()))
        layout.addWidget(self.lang_combo); layout.addWidget(self.theme_combo)
        return header

    def _build_source_card(self):
        box = QGroupBox(); layout = QVBoxLayout(box)
        self.source = QLineEdit(); self.source.setReadOnly(True); self.source.setPlaceholderText(self.tr("source_placeholder")); layout.addWidget(self.source)
        source_buttons = QHBoxLayout()
        for key, slot in (("add_archive", self.choose_archive), ("add_folder", self.choose_folder), ("read", self.load_list)):
            button = self.button(key, slot); button.setMinimumWidth(0); source_buttons.addWidget(button, 1)
        layout.addLayout(source_buttons)
        pass_row = QHBoxLayout(); self.archive_pass = QLineEdit(); self.archive_pass.setEchoMode(QLineEdit.EchoMode.Password); pass_row.addWidget(self.archive_pass, 1)
        self.show_archive_pass = QCheckBox(); self.show_archive_pass.toggled.connect(lambda on: self.archive_pass.setEchoMode(QLineEdit.EchoMode.Normal if on else QLineEdit.EchoMode.Password)); pass_row.addWidget(self.show_archive_pass); layout.addWidget(self._row_with_label("archive_pass", pass_row))
        self.archive_hint = self.label("archive_hint"); self.archive_hint.setObjectName("hint"); self.archive_hint.setWordWrap(True); layout.addWidget(self.archive_hint)
        layout.addStretch(1)
        return box

    def _build_list_card(self):
        box = QGroupBox(); layout = QVBoxLayout(box)
        self.table = ImageTable(); self.list = self.table; self.table.setHorizontalHeaderLabels(["", "", "", ""]); self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents); self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Interactive); self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch); self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        self.table.itemSelectionChanged.connect(self.selection_changed); self.table.itemChanged.connect(self.item_changed); self.table.orderChanged.connect(self.order_changed); self.table.sourceDropped.connect(self.set_source); layout.addWidget(self.table, 1)
        actions = QGridLayout()
        for index, (key, slot) in enumerate((("top", lambda: self.move_selected(-999)), ("up", lambda: self.move_selected(-1)), ("down", lambda: self.move_selected(1)), ("bottom", lambda: self.move_selected(999)), ("reverse", self.reverse), ("restore", self.restore_items), ("remove", self.remove_selected), ("clear", self.clear_list))):
            button = self.button(key, slot); button.setMinimumWidth(0)
            actions.addWidget(button, index // 4, index % 4)
        layout.addLayout(actions)
        return box

    def _build_preview_card(self):
        box = QGroupBox(); layout = QVBoxLayout(box)
        top = QHBoxLayout(); top.addStretch(1)
        self.preview_toggle = QCheckBox(self.tr("preview_toggle")); self.preview_toggle.setChecked(self.preview_enabled); self.preview_toggle.toggled.connect(self.toggle_preview); top.addWidget(self.preview_toggle); layout.addLayout(top)
        tools = QHBoxLayout()
        for key, slot in (("rotate_left", lambda: self.transform_selected(-90, 0)), ("rotate_right", lambda: self.transform_selected(90, 0)), ("mirror_h", lambda: self.transform_selected(0, 1)), ("mirror_v", lambda: self.transform_selected(0, 2))):
            button = self.button(key, slot); button.setMinimumWidth(0); tools.addWidget(button, 1)
        layout.addLayout(tools)
        self.preview_canvas = QFrame(); self.preview_canvas.setObjectName("previewCanvas"); self.preview_grid = QGridLayout(self.preview_canvas); self.preview_grid.setContentsMargins(8, 8, 8, 8); self.preview_grid.setSpacing(6); layout.addWidget(self.preview_canvas, 1)
        self.preview_message = QLabel(self.tr("no_preview")); self.preview_message.setAlignment(Qt.AlignmentFlag.AlignCenter); self.preview_message.setWordWrap(True); self.preview_grid.addWidget(self.preview_message, 0, 0)
        self.details = QLabel(); self.details.setObjectName("hint"); self.details.setWordWrap(True); layout.addWidget(self.details)
        nav = QHBoxLayout(); self.prev_button = self.button("prev", self.prev_image); self.next_button = self.button("next", self.next_image); self.copy_button = self.button("copy", self.copy_path); self.reveal_button = self.button("reveal", self.reveal_path)
        for b in (self.prev_button, self.next_button, self.copy_button, self.reveal_button): b.setMinimumWidth(0); nav.addWidget(b, 1)
        layout.addLayout(nav); self._set_preview_buttons(False)
        return box

    def _build_security_card(self):
        box = QGroupBox(); form = QFormLayout(box)
        self.pdf_pass = QLineEdit(); self.pdf_pass.setEchoMode(QLineEdit.EchoMode.Password); self.pdf_pass.textChanged.connect(self.password_changed)
        self.pdf_pass_confirm = QLineEdit(); self.pdf_pass_confirm.setEchoMode(QLineEdit.EchoMode.Password); self.pdf_pass_confirm.textChanged.connect(self.password_changed)
        self.show_pdf_pass = QCheckBox(); self.show_pdf_pass.toggled.connect(self.toggle_pdf_password)
        p1 = QHBoxLayout(); p1.addWidget(self.pdf_pass, 1); p1.addWidget(self.show_pdf_pass); form.addRow(self.label("pdf_password"), p1)
        form.addRow(self.label("pdf_confirm"), self.pdf_pass_confirm)
        self.permission = QComboBox(); self.permission.addItem("", 0); self.permission.addItem("", 1); self.permission.addItem("", 2); form.addRow(self.label("permission"), self.permission)
        self.password_hint = self.label("password_hint"); self.password_hint.setObjectName("hint"); self.password_hint.setWordWrap(True); form.addRow("", self.password_hint)
        return box

    def _build_compression_card(self):
        box = QGroupBox(); form = QFormLayout(box)
        self.compression_mode = QComboBox(); self.compression_mode.addItem("", "target-mb"); self.compression_mode.addItem("", "preset"); self.compression_mode.addItem("", "lossless"); self.compression_mode.currentIndexChanged.connect(self.compression_mode_changed); form.addRow(self.label("compression_mode"), self.compression_mode)
        self.preset = QComboBox(); self.preset.addItem("", "screen"); self.preset.addItem("", "balanced"); self.preset.addItem("", "print"); self.preset.addItem("", "small"); form.addRow(self.label("preset"), self.preset)
        presets = QHBoxLayout(); mobile = self.button("mobile", self.apply_mobile_preset); compact = self.button("compact", self.apply_compact_preset); mobile.setMinimumWidth(0); compact.setMinimumWidth(0); presets.addWidget(mobile, 1); presets.addWidget(compact, 1); form.addRow("", presets)
        self.target = QSpinBox(); self.target.setRange(1, 500); self.target.setValue(20); self.target.setSuffix(" MB")
        self.edge = QSpinBox(); self.edge.setRange(400, 6000); self.edge.setValue(1600); self.edge.setSuffix(" px")
        form.addRow(self.label("target"), self.target); form.addRow(self.label("edge"), self.edge)
        self.quality = QSlider(Qt.Orientation.Horizontal); self.quality.setRange(25, 95); self.quality.setValue(82); self.quality.valueChanged.connect(self.update_quality)
        self.quality_info = QLabel(); self.quality_info.setMinimumWidth(85); qrow = QHBoxLayout(); qrow.addWidget(self.quality, 1); qrow.addWidget(self.quality_info); form.addRow(self.label("quality"), qrow)
        self.page_mode = QComboBox(); self.page_mode.addItem("", "image"); self.page_mode.addItem("", "fit"); self.page_mode.addItem("", "paper"); self.page_mode.currentIndexChanged.connect(self.page_mode_changed); form.addRow(self.label("page"), self.page_mode)
        self.paper_label = self.label("paper"); self.paper = QComboBox(); self.paper.addItems(["A4", "A5", "Letter", "Legal"]); form.addRow(self.paper_label, self.paper); self.paper_label.setVisible(False); self.paper.setVisible(False)
        advanced = self.button("advanced", self.show_advanced); form.addRow("", advanced)
        return box

    def _build_output_card(self):
        box = QGroupBox(); form = QFormLayout(box)
        self.output = QLineEdit(); self.output.textChanged.connect(self.output_changed); outrow = QHBoxLayout(); outrow.addWidget(self.output, 1); outrow.addWidget(self.button("choose_output", self.choose_output)); form.addRow(self.label("output_path"), outrow)
        self.report = QCheckBox(self.tr("report")); self.report.setChecked(True); form.addRow("", self.report)
        form.addRow("", QLabel(""))
        return box

    def _build_footer(self):
        bar = QFrame(); bar.setObjectName("bottomBar"); layout = QHBoxLayout(bar); layout.setContentsMargins(4, 4, 4, 4)
        self.status = QLabel(self.tr("ready")); self.status.setObjectName("status"); layout.addWidget(self.status); self.progress = QProgressBar(); self.progress.setRange(0, 100); self.progress.setValue(0); layout.addWidget(self.progress, 1)
        self.show_result_button = self.button("show_result", self.show_result); self.reveal_result_button = self.button("reveal_result", self.reveal_result); self.queue_button = self.button("queue", self.show_queue); self.add_queue_button = self.button("add_queue", self.add_to_queue); self.cancel_button = self.button("cancel", self.cancel_task); self.cancel = self.cancel_button; self.generate_button = self.button("generate", self.build); self.generate = self.generate_button; self.generate_button.setObjectName("primary")
        for b in (self.show_result_button, self.reveal_result_button, self.queue_button, self.add_queue_button, self.cancel_button, self.generate_button): b.setMinimumWidth(0); layout.addWidget(b, 1 if b is not self.generate_button else 2)
        self.show_result_button.setEnabled(False); self.reveal_result_button.setEnabled(False); self.cancel_button.setEnabled(False)
        return bar

    def _row_with_label(self, key, child):
        row = QWidget(); lay = QHBoxLayout(row); lay.setContentsMargins(0, 0, 0, 0); lay.addWidget(self.label(key))
        if isinstance(child, QLayout): lay.addLayout(child, 1)
        else: lay.addWidget(child, 1)
        return row

    def _build_menu(self):
        file_menu = self.menuBar().addMenu(""); view_menu = self.menuBar().addMenu(""); help_menu = self.menuBar().addMenu("")
        self._menus = {"file": file_menu, "view": view_menu, "help": help_menu}
        self._menus["file_actions"] = []
        for key, slot in (("add_archive", self.choose_archive), ("add_folder", self.choose_folder), ("generate", self.build)):
            action = QAction("", self); action.triggered.connect(slot); file_menu.addAction(action); self._menus["file_actions"].append((action, key))
        file_menu.addSeparator(); exit_action = QAction("", self); exit_action.triggered.connect(self.close); file_menu.addAction(exit_action); self._menus["exit"] = exit_action
        self._menus["reset"] = QAction("", self); self._menus["reset"].triggered.connect(self.reset_layout); view_menu.addAction(self._menus["reset"])
        self._menus["about"] = QAction("", self); self._menus["about"].triggered.connect(self.about); help_menu.addAction(self._menus["about"])

    def apply_preferences(self):
        mode = str(self.settings.value("theme", "auto"))
        if mode not in {"auto", "light", "dark"}: mode = "auto"
        theme.set_theme(mode, notify=False); theme.apply(); self.theme_combo.setCurrentIndex(["auto", "light", "dark"].index(mode)); self.lang_combo.setCurrentIndex(0 if self.lang == "zh" else 1); self.retranslate()

    def set_theme(self, mode):
        if mode not in {"auto", "light", "dark"}: return
        theme.set_theme(mode); self.settings.setValue("theme", mode)

    def set_language(self, lang):
        if lang not in {"zh", "en"}: return
        self.lang = lang; self.settings.setValue("language", lang); self.retranslate(); self.render_logs()

    def retranslate(self):
        title = self.tr("app_title")
        self.setWindowTitle(f"{title}  ·  v{VERSION}"); self.header_title.setText(title); self.step_source.setText(self.tr("step_source")); self.step_preview.setText(self.tr("step_preview")); self.step_output.setText(self.tr("step_output"))
        if self._auto_output and self.source_path:
            source = Path(self.source_path); base = source.stem if source.is_file() else source.name
            self._set_auto_output(str(source.with_name(base + self.tr("out_suffix") + ".pdf")))
        self.source_card.setTitle(self.tr("source")); self.list_card.setTitle(self.tr("list_custom" if self._is_custom_order() else "list")); self.preview_card.setTitle(self.tr("preview")); self.security_card.setTitle(self.tr("pdf_security")); self.compression_card.setTitle(self.tr("compression")); self.output_card.setTitle(self.tr("output"))
        self.lang_combo.setItemText(0, self.tr("zh")); self.lang_combo.setItemText(1, self.tr("en")); self.theme_combo.setItemText(0, self.tr("auto")); self.theme_combo.setItemText(1, self.tr("light")); self.theme_combo.setItemText(2, self.tr("dark"))
        for key, widget in self._labels.items(): widget.setText(self.tr(key))
        for key, widget in self._buttons.items(): widget.setText(self.tr(key))
        self.source.setPlaceholderText(self.tr("source_placeholder")); self.archive_hint.setText(self.tr("archive_hint")); self.preview_toggle.setText(self.tr("preview_toggle")); self.show_archive_pass.setText(self.tr("show")); self.show_pdf_pass.setText(self.tr("show")); self.report.setText(self.tr("report")); self.password_hint.setText(self.tr("password_hint")); self.version_badge.setText(f"v{VERSION}")
        self.permission.setItemText(0, self.tr("read_only")); self.permission.setItemText(1, self.tr("read_print")); self.permission.setItemText(2, self.tr("allow_all")); self.page_mode.setItemText(0, self.tr("page_image")); self.page_mode.setItemText(1, self.tr("page_fit")); self.page_mode.setItemText(2, self.tr("page_paper")); self.compression_mode.setItemText(0, self.tr("mode_target")); self.compression_mode.setItemText(1, self.tr("mode_preset")); self.compression_mode.setItemText(2, self.tr("mode_lossless")); self.preset.setItemText(0, self.tr("preset_screen")); self.preset.setItemText(1, self.tr("preset_balanced")); self.preset.setItemText(2, self.tr("preset_print")); self.preset.setItemText(3, self.tr("preset_small"))
        self.table.setHorizontalHeaderLabels([self.tr("col_no"), self.tr("col_name"), self.tr("col_path"), self.tr("col_size")]); self._menus["file"].setTitle(self.tr("file")); self._menus["view"].setTitle(self.tr("view")); self._menus["help"].setTitle(self.tr("help")); self._menus["reset"].setText(self.tr("restore_layout")); self._menus["about"].setText(self.tr("about")); self._menus["exit"].setText(self.tr("exit"))
        for action, key in self._menus["file_actions"]: action.setText(self.tr(key))
        if hasattr(self, "preview_message"):
            if not self.preview_enabled: self.preview_message.setText(self.tr("preview_off"))
            elif self.table.currentRow() < 0: self.preview_message.setText(self.tr("no_preview"))
        if not self._active() and not self._last_error: self._status(self.tr("ready"))
        self.update_quality(); self.page_mode_changed(); self.update_details()

    def _build_layout_key(self, key):
        return f"layout/{key}"

    def save_layout(self):
        for key, splitter in (("main", self.main_split), ("columns", self.main_split.widget(0)), ("left", self.main_split.widget(0).widget(0)), ("right", self.main_split.widget(0).widget(2))):
            try: self.settings.setValue(self._build_layout_key(key), splitter.saveState().toBase64().data().decode("ascii"))
            except Exception: pass
        self.settings.setValue("geometry", self.saveGeometry().toBase64().data().decode("ascii"))

    def restore_layout(self):
        geometry = self.settings.value("geometry")
        if geometry:
            try: self.restoreGeometry(QByteArray.fromBase64(str(geometry).encode("ascii")))
            except Exception: pass
        mapping = (("main", self.main_split), ("columns", self.main_split.widget(0)), ("left", self.main_split.widget(0).widget(0)), ("right", self.main_split.widget(0).widget(2)))
        for key, splitter in mapping:
            value = self.settings.value(self._build_layout_key(key))
            if value:
                try: splitter.restoreState(QByteArray.fromBase64(str(value).encode("ascii")))
                except Exception: pass

    def reset_layout(self):
        self.settings.remove("geometry")
        for key in ("main", "columns", "left", "right"): self.settings.remove(self._build_layout_key(key))
        self.resize(1440, 900); QTimer.singleShot(0, self._reset_splitters)

    def _reset_splitters(self):
        self.main_split.setSizes([self.height() - 190, 150])
        columns = self.main_split.widget(0)
        columns.setSizes([max(320, int(columns.width() * 0.30)), max(420, int(columns.width() * 0.42)), max(320, int(columns.width() * 0.28))])
        columns.widget(0).setSizes([180, max(220, columns.widget(0).height() - 190)])
        columns.widget(2).setSizes([160, 230, max(180, columns.widget(2).height() - 410)])

    def _status(self, text: str, color: str | None = None):
        self.status.setText(text); self.status.setStyleSheet(f"color: {color};" if color else "")

    def _append_log(self, text: str, event: dict | None = None):
        self._log_records.append(("event", copy.deepcopy(event)) if event is not None else ("text", text)); self.logs.appendPlainText(text)

    def _append_event(self, key: str, *args):
        event = {"ui_key": key, "args": list(args)}
        self._log_records.append(("event", event)); self.logs.appendPlainText(self.event_text(event))

    def render_logs(self):
        self.logs.clear()
        for kind, value in self._log_records:
            self.logs.appendPlainText(self.event_text(value) if kind == "event" else str(value))

    def event_text(self, event: dict) -> str:
        ui_key = event.get("ui_key") if isinstance(event, dict) else None
        if ui_key:
            text = self.tr(str(ui_key))
            for i, value in enumerate(event.get("args", [])): text = text.replace("{" + str(i) + "}", str(value))
            return text
        key = event.get("key") if isinstance(event, dict) else None
        if key:
            entry = self.messages.get(key, {}) if isinstance(self.messages, dict) else {}
            text = entry.get("en" if self.lang == "en" else "zh") if isinstance(entry, dict) else None
            if text:
                for i, value in enumerate(event.get("args", [])): text = text.replace("{" + str(i) + "}", str(value))
                return text
        return str((event or {}).get("message") or key or self.tr("error_unknown"))

    def _active(self):
        return self.client.is_running()

    def _launch_error(self, exc: Exception) -> str:
        if isinstance(exc, FileNotFoundError): return self.tr("error_helper")
        if isinstance(exc, RuntimeError): return self.tr("busy")
        return str(exc)

    def set_source(self, path: str):
        if not path: return
        if self._active() and self.job_kind != "thumb": self._status(self.tr("source_busy"), "#d97706"); return
        if self._active() and self.job_kind == "thumb":
            self.client.terminate(); self.active_task_id = None
        path = str(Path(path).expanduser())
        self.source_path = path; self.source.setText(path); self.items = []; self.original_items = []; self.populate_table(); self._clear_preview(); self.result_path = ""; self.show_result_button.setEnabled(False); self.reveal_result_button.setEnabled(False)
        p = Path(path); suffix = p.suffix.lower(); self.source_kind = "folder" if p.is_dir() else ("image" if suffix in {".jpg", ".jpeg", ".jfif", ".png", ".gif", ".bmp", ".tif", ".tiff", ".webp"} else "archive"); self.archive_pass.setEnabled(self.source_kind == "archive"); self.show_archive_pass.setEnabled(self.source_kind == "archive")
        base = p.stem if p.is_file() else p.name; self._set_auto_output(str(p.with_name(base + self.tr("out_suffix") + ".pdf")))
        self._status(self.tr("ready")); self.progress.setValue(0)
        if p.is_dir(): QTimer.singleShot(0, self.load_list)

    def _set_auto_output(self, value: str):
        self._auto_output = True; self.output.blockSignals(True); self.output.setText(value); self.output.blockSignals(False)

    def output_changed(self, value):
        if not self.output.signalsBlocked(): self._auto_output = False

    def choose_folder(self):
        path = QFileDialog.getExistingDirectory(self, self.tr("add_folder"));
        if path: self.set_source(path)

    def choose_archive(self):
        path, _ = QFileDialog.getOpenFileName(self, self.tr("add_archive"), "", "Archives (*.zip *.7z *.rar);;All files (*.*)")
        if path: self.set_source(path)

    def choose_output(self):
        path, _ = QFileDialog.getSaveFileName(self, self.tr("choose_output"), self.output.text() or "output.pdf", "PDF (*.pdf)")
        if path: self.output.setText(path)

    def load_list(self):
        if not self.source_path: self._status(self.tr("missing"), "#dc2626"); return
        if self._active():
            if self.job_kind == "thumb": self.client.terminate()
            else: self._status(self.tr("busy"), "#d97706"); return
        self.progress.setValue(0); self.items = []; self.original_items = []; self.populate_table(); self._clear_preview(); self.job_kind = "list"; self._last_error = ""; self._status(self.tr("reading")); self._append_event("reading")
        try: self.active_task_id = self.client.run(["list", "--src", self.source_path, "--archive-pass-stdin"], {"archivePass": self.archive_pass.text()})
        except (OSError, RuntimeError) as exc: self.active_task_id = None; message = self._launch_error(exc); self._status(message, "#dc2626"); self._append_log(message)

    def _permission_flags(self):
        value = int(self.permission.currentData() or 0)
        if self._advanced.get("customPermissions") is not None: return self._advanced["customPermissions"]
        return (False, False, False, False) if value == 0 else ((True, False, False, False) if value == 1 else (True, True, True, True))

    def build_args(self):
        out = self.output.text().strip()
        selected = [x for x in self.items if x.get("enabled", True)]
        if not self.source_path or not selected or not out:
            self._status(self.tr("missing"), "#dc2626"); return None
        if Path(out).exists() and Path(out).is_dir(): self._status(self.tr("err.outIsDir") if "err.outIsDir" in self.messages else self.tr("missing"), "#dc2626"); return None
        if self.pdf_pass.text() != self.pdf_pass_confirm.text(): self._status(self.tr("password_mismatch"), "#dc2626"); return None
        if not 1 <= self.target.value() <= 500: self._status(self.tr("invalid_target"), "#dc2626"); return None
        if not 400 <= self.edge.value() <= 6000: self._status(self.tr("invalid_edge"), "#dc2626"); return None
        if not 25 <= self.quality.value() <= 95: self._status(self.tr("invalid_quality"), "#dc2626"); return None
        page = self.page_mode.currentData(); max_index = max((int(x.get("index", 0)) for x in self.original_items or self.items), default=-1); rotations = ["0"] * (max_index + 1); mirrors = ["0"] * (max_index + 1)
        for item in self.items:
            idx = int(item.get("index", -1))
            if 0 <= idx < len(rotations): rotations[idx] = str(int(item.get("rotation", 0)) % 360); mirrors[idx] = str(int(item.get("mirror", 0)) & 3)
        allow_print, allow_copy, allow_modify, allow_annotate = self._permission_flags()
        compression_mode = str(self.compression_mode.currentData() or "target-mb")
        args = ["build", "--src", self.source_path, "--secrets-stdin", "--out", out, "--target-mb", str(self.target.value()), "--max-edge", str(self.edge.value()), "--quality", str(self.quality.value()), "--compression-mode", compression_mode, "--page", page, "--lang", self.lang, "--title", self.tr("default_title"), "--order", ",".join(str(x["index"]) for x in selected), "--rotations", ",".join(rotations), "--mirrors", ",".join(mirrors), f"--allow-print={str(allow_print).lower()}", f"--allow-copy={str(allow_copy).lower()}", f"--allow-modify={str(allow_modify).lower()}", f"--allow-annotate={str(allow_annotate).lower()}", f"--bookmarks={str(bool(self._advanced.get('bookmarks', True))).lower()}", "--dpi-source", str(self._advanced.get("dpiSource", "auto")), "--fixed-dpi", str(self._advanced.get("fixedDpi", 150.0)), "--margin-mm", str(self._advanced.get("margin", 0.0))]
        if compression_mode == "preset": args += ["--preset", str(self.preset.currentData() or "balanced")]
        if page == "paper": args += ["--paper", str(self.paper.currentText())]
        if self.report.isChecked(): args += ["--error-log", str(Path(out).with_name(Path(out).stem + ("_error_report.log" if self.lang == "en" else "_错误报告.log")))]
        return args

    def build(self):
        if self._active():
            if self.job_kind == "thumb": self.client.terminate()
            else: self._status(self.tr("busy"), "#d97706"); return
        args = self.build_args()
        if not args: return
        self._start_build(args, {"archivePass": self.archive_pass.text(), "pdfPass": self.pdf_pass.text(), "ownerPass": self._advanced.get("ownerPass", "")})

    def _start_build(self, args, secrets, queued=False):
        self.job_kind = "build"; self._cancel_requested = False; self._build_succeeded = False; self._last_error = ""; self.result_path = ""; self.show_result_button.setEnabled(False); self.reveal_result_button.setEnabled(False); self.progress.setValue(0); self.cancel_button.setEnabled(True); self.generate_button.setEnabled(False); self._status(self.tr("generating")); self._queue_current = self._queue_current if queued else None
        try: self.active_task_id = self.client.run(args, secrets)
        except (OSError, RuntimeError) as exc:
            self.active_task_id = None; self.job_kind = ""; self.generate_button.setEnabled(True); self.cancel_button.setEnabled(False)
            message = self._launch_error(exc); self._status(message, "#dc2626"); self._append_log(message)
            if self._queue_current is not None:
                self._queue_current["status"] = "failed"; self._queue_current["detail"] = self.tr("queue_failed"); self.refresh_queue_dialog(); self._queue_current = None
                self.queue_running = False

    def cancel_task(self):
        if not self._active(): return
        if self.job_kind == "build": self._cancel_requested = True; self.queue_running = False; self.client.cancel(); self._status(self.tr("stop_requested"), "#d97706")
        else: self.client.terminate(); self._status(self.tr("cancelled"), "#d97706")

    def order_changed(self): self.sync_items_from_table(); self.list_card.setTitle(self.tr("list_custom" if self._is_custom_order() else "list")); self._update_preview_after_order()

    def _is_custom_order(self): return [x.get("index") for x in self.items] != [x.get("index") for x in self.original_items]

    def sync_items_from_table(self):
        by_index = {int(item.get("index", -1)): item for item in self.items}; ordered = []
        for row in range(self.table.rowCount()):
            cell = self.table.item(row, 0); idx = int(cell.data(Qt.ItemDataRole.UserRole)) if cell and cell.data(Qt.ItemDataRole.UserRole) is not None else -1
            if idx in by_index:
                item = by_index[idx]; item["enabled"] = cell.checkState() == Qt.CheckState.Checked; ordered.append(item)
        if ordered: self.items = ordered

    def populate_table(self, selected_indices=None):
        selected_indices = set(selected_indices or [])
        self.table.blockSignals(True); self.table.setRowCount(0)
        for row, item in enumerate(self.items):
            self.table.insertRow(row); no = QTableWidgetItem(str(row + 1)); no.setData(Qt.ItemDataRole.UserRole, int(item.get("index", row))); no.setFlags(no.flags() | Qt.ItemFlag.ItemIsUserCheckable); no.setCheckState(Qt.CheckState.Checked if item.get("enabled", True) else Qt.CheckState.Unchecked); self.table.setItem(row, 0, no)
            name = QTableWidgetItem(str(item.get("name", ""))); name.setToolTip(str(item.get("name", ""))); self.table.setItem(row, 1, name); path = QTableWidgetItem(str(item.get("path", ""))); path.setToolTip(str(item.get("path", ""))); self.table.setItem(row, 2, path); self.table.setItem(row, 3, QTableWidgetItem(str(item.get("sizeText", ""))))
        selection = self.table.selectionModel()
        current_row = next((row for row, item in enumerate(self.items) if int(item.get("index", -1)) in selected_indices), -1)
        if current_row >= 0:
            self.table.setCurrentCell(current_row, 0)
        for row, item in enumerate(self.items):
            if int(item.get("index", -1)) in selected_indices:
                index = self.table.model().index(row, 0)
                selection.select(index, QItemSelectionModel.SelectionFlag.Select | QItemSelectionModel.SelectionFlag.Rows)
        self.table.blockSignals(False)

    def item_changed(self, item):
        if item.column() == 0: self.sync_items_from_table()

    def selection_changed(self):
        rows = self._selected_rows(); self._set_preview_buttons(bool(rows)); self.preview_selected(self.table.currentRow())

    def move_selected(self, delta):
        rows = self._selected_rows()
        if not rows: return
        selected = {int(self.items[i].get("index", -1)) for i in rows}
        if delta < -1:
            if rows[0] == 0: return
            moving = [self.items[i] for i in rows]
            self.items = [item for i, item in enumerate(self.items) if i not in rows]
            self.items[0:0] = moving
        elif delta > 1:
            if rows[-1] == len(self.items) - 1: return
            moving = [self.items[i] for i in rows]
            self.items = [item for i, item in enumerate(self.items) if i not in rows]
            self.items.extend(moving)
        elif delta < 0:
            for row in rows:
                if row > 0 and row - 1 not in rows:
                    self.items[row - 1], self.items[row] = self.items[row], self.items[row - 1]
        else:
            for row in reversed(rows):
                if row < len(self.items) - 1 and row + 1 not in rows:
                    self.items[row], self.items[row + 1] = self.items[row + 1], self.items[row]
        self.populate_table(selected); self.order_changed()

    def reverse(self):
        selected = {int(self.items[i].get("index", -1)) for i in range(len(self.items)) if self.table.item(i, 0) and self.table.item(i, 0).isSelected()}; self.items.reverse(); self.populate_table(selected); self.order_changed()

    def restore_items(self):
        self.items = copy.deepcopy(self.original_items); self.populate_table(); self.order_changed(); self._append_event("restore")

    def remove_selected(self):
        selected = {i.row() for i in self.table.selectedItems()}; self.items = [item for i, item in enumerate(self.items) if i not in selected]; self.populate_table(); self.order_changed()

    def clear_list(self): self.items = []; self.original_items = []; self.populate_table(); self._clear_preview(); self.list_card.setTitle(self.tr("list"))

    def _selected_rows(self): return sorted({i.row() for i in self.table.selectedItems() if i.row() >= 0})

    def transform_selected(self, degrees=0, mirror_bit=0):
        rows = self._selected_rows()
        if not rows: return
        selected_indices = set()
        for row in rows:
            item = self.items[row]; item["rotation"] = (int(item.get("rotation", 0)) + degrees) % 360; item["mirror"] = int(item.get("mirror", 0)) ^ mirror_bit; selected_indices.add(int(item.get("index", -1)))
        self.populate_table(selected_indices); self._update_preview_after_order()

    def prev_image(self):
        row = self.table.currentRow();
        if row > 0: self.table.selectRow(row - 1)

    def next_image(self):
        row = self.table.currentRow();
        if 0 <= row < self.table.rowCount() - 1: self.table.selectRow(row + 1)

    def copy_path(self):
        row = self.table.currentRow();
        if row < 0 or row >= len(self.items): return
        item = self.items[row]; value = str(Path(self.source_path) / item.get("path", "")) if self.source_kind == "folder" else f"{self.source_path} → {item.get('path', '')}"
        QApplication.clipboard().setText(value); self._status(self.tr("copy"))

    def reveal_path(self):
        row = self.table.currentRow();
        if row < 0 or row >= len(self.items): return
        item = self.items[row]; path = Path(self.source_path) / item.get("path", "") if self.source_kind == "folder" else Path(self.source_path)
        if sys.platform == "win32" and self.source_kind == "folder":
            try: subprocess.Popen(["explorer", "/select,", str(path)])
            except OSError: pass
        else: QDesktopServices.openUrl(QUrl.fromLocalFile(str(path)))

    def _set_preview_buttons(self, enabled):
        for b in (self.prev_button, self.next_button, self.copy_button, self.reveal_button): b.setEnabled(enabled)

    def _clear_preview(self):
        while self.preview_grid.count():
            child = self.preview_grid.takeAt(0); widget = child.widget()
            if widget: widget.deleteLater()
        self.preview_message = QLabel(self.tr("no_preview")); self.preview_message.setAlignment(Qt.AlignmentFlag.AlignCenter); self.preview_message.setWordWrap(True); self.preview_grid.addWidget(self.preview_message, 0, 0); self.details.clear(); self._preview_cells = {}; self._preview_files = {}; self._preview_queue = []; self._pending_preview_rows = None

    def _stop_preview_jobs(self):
        if self._active() and self.job_kind == "thumb":
            self.client.terminate()
        self._thumb_sequence += 1
        self._thumb_request = None
        self._preview_queue = []
        for path in list(self._preview_files.values()):
            try: Path(path).unlink(missing_ok=True)
            except OSError: pass
        self._preview_files = {}

    def toggle_preview(self, enabled):
        self.preview_enabled = bool(enabled); self.settings.setValue("preview", self.preview_enabled)
        if not self.preview_enabled: self._stop_preview_jobs()
        self._update_preview_after_order()

    def _update_preview_after_order(self):
        rows = self._selected_rows(); self.start_preview(rows)

    def start_preview(self, rows):
        self._stop_preview_jobs()
        self._clear_preview(); self.update_details()
        if not rows: return
        if not self.preview_enabled:
            self.preview_message.setText(self.tr("preview_off")); return
        rows = rows[:9]; self._preview_batch_rows = rows; self._preview_queue = list(rows); self._preview_cells = {}
        while self.preview_grid.count():
            child = self.preview_grid.takeAt(0); widget = child.widget()
            if widget: widget.deleteLater()
        columns = 1 if len(rows) == 1 else (2 if len(rows) <= 4 else 3)
        for pos, row in enumerate(rows):
            cell = QLabel(self.tr("reading")); cell.setAlignment(Qt.AlignmentFlag.AlignCenter); cell.setMinimumSize(120, 100); cell.setStyleSheet("border: 1px solid palette(mid); border-radius: 8px;"); self.preview_grid.addWidget(cell, pos // columns, pos % columns); self._preview_cells[row] = cell
        self._start_next_thumbnail()

    def _start_next_thumbnail(self):
        if not self._preview_queue: return
        if self._active():
            self._pending_preview_rows = list(self._preview_batch_rows); return
        row = self._preview_queue.pop(0)
        if row < 0 or row >= len(self.items): self._start_next_thumbnail(); return
        item = self.items[row]; self._thumb_sequence += 1; seq = self._thumb_sequence; out = self.preview_dir / f"preview-{seq}.jpg"; self._thumb_request = (seq, row, int(item.get("index", row)))
        self.job_kind = "thumb"
        try: self.active_task_id = self.client.run(["thumb", "--src", self.source_path, "--archive-pass-stdin", "--index", str(item.get("index", row)), "--out", str(out), "--max-edge", "1000" if len(self._preview_batch_rows) > 1 else "1600", "--rotate", str(item.get("rotation", 0)), "--mirror", str(item.get("mirror", 0))], {"archivePass": self.archive_pass.text()})
        except (OSError, RuntimeError) as exc: self._status(self._launch_error(exc), "#dc2626"); self._start_next_thumbnail()

    def preview_selected(self, row):
        rows = self._selected_rows()
        if not rows and 0 <= row < len(self.items): rows = [row]
        self._set_preview_buttons(bool(rows)); self._pending_preview_rows = list(rows)
        if self._active() and self.job_kind == "thumb": self._stop_preview_jobs()
        elif self._active(): return
        self.start_preview(rows)

    def update_details(self):
        row = self.table.currentRow(); selected = self._selected_rows()
        if row < 0 or row >= len(self.items): self.details.setText(self.tr("no_preview")); return
        item = self.items[row]; total = len(self.items); path_label = self.tr("source_location") + ": " + (str(item.get("path", "")) if self.source_kind != "folder" else str(Path(self.source_path) / item.get("path", ""))); text = self.tr("selected_item").format(row + 1, total, item.get("name", "")) + "\n" + path_label
        if selected: text += "\n" + self.tr("selected").format(len(selected))
        if item.get("width") and item.get("height"): text += "\n" + self.tr("dimensions") + f": {item['width']} × {item['height']}"
        if item.get("rotation"): text += "\n" + self.tr("manual_rotation").format(item.get("rotation"))
        self.details.setText(text)

    def page_mode_changed(self):
        paper = self.page_mode.currentData() == "paper"; self.paper_label.setVisible(paper); self.paper.setVisible(paper)

    def compression_mode_changed(self):
        mode = str(self.compression_mode.currentData() or "target-mb")
        self.preset.setEnabled(mode == "preset")
        self.target.setEnabled(mode != "lossless")
        self.edge.setEnabled(mode != "lossless")
        self.quality.setEnabled(mode != "lossless")

    def quality_grade(self, q):
        return self.tr("quality_poor" if q < 40 else "quality_fair" if q < 55 else "quality_medium" if q < 70 else "quality_good" if q < 83 else "quality_fine" if q < 93 else "quality_best")

    def update_quality(self): self.quality_info.setText(f"{self.quality.value()} · {self.quality_grade(self.quality.value())}")

    def apply_mobile_preset(self): self.target.setValue(10); self.edge.setValue(1200); self.quality.setValue(70); self.preset.setCurrentIndex(0); self.compression_mode.setCurrentIndex(1); self.page_mode.setCurrentIndex(0); self._append_event("mobile")
    def apply_compact_preset(self): self.target.setValue(5); self.edge.setValue(1000); self.quality.setValue(58); self.preset.setCurrentIndex(3); self.compression_mode.setCurrentIndex(1); self.page_mode.setCurrentIndex(0); self._append_event("compact")

    def password_changed(self):
        if self.pdf_pass_confirm.text() and self.pdf_pass.text() != self.pdf_pass_confirm.text(): self._status(self.tr("password_mismatch"), "#dc2626")

    def toggle_pdf_password(self, enabled):
        mode = QLineEdit.EchoMode.Normal if enabled else QLineEdit.EchoMode.Password; self.pdf_pass.setEchoMode(mode); self.pdf_pass_confirm.setEchoMode(mode)

    def show_advanced(self):
        dialog = QDialog(self); dialog.setWindowTitle(self.tr("advanced_title")); form = QFormLayout(dialog)
        owner = QLineEdit(str(self._advanced.get("ownerPass", ""))); owner.setEchoMode(QLineEdit.EchoMode.Password); form.addRow(self.tr("owner_pass"), owner)
        bookmarks = QCheckBox(self.tr("bookmarks")); bookmarks.setChecked(bool(self._advanced.get("bookmarks", True))); form.addRow("", bookmarks)
        dpi = QComboBox(); dpi.addItem(self.tr("auto_dpi"), "auto"); dpi.addItem(self.tr("fixed_dpi"), "fixed"); dpi.setCurrentIndex(0 if self._advanced.get("dpiSource") == "auto" else 1); form.addRow(self.tr("dpi_source"), dpi)
        fixed = QDoubleSpinBox(); fixed.setRange(36, 1200); fixed.setValue(float(self._advanced.get("fixedDpi", 150))); fixed.setSuffix(" dpi"); form.addRow(self.tr("fixed_dpi"), fixed)
        margin = QDoubleSpinBox(); margin.setRange(0, 50); margin.setValue(float(self._advanced.get("margin", 0))); margin.setSuffix(" mm"); form.addRow(self.tr("margin"), margin)
        custom_permissions = self._advanced.get("customPermissions")
        if custom_permissions is None:
            custom_permissions = self._permission_flags()
        custom = QCheckBox(self.tr("custom_permissions")); custom.setChecked(self._advanced.get("customPermissions") is not None); form.addRow(self.tr("permission"), custom)
        checks = []
        for key in ("allow_print", "allow_copy", "allow_modify", "allow_annotate"):
            c = QCheckBox(self.tr(key)); c.setChecked(bool(custom_permissions[len(checks)])); form.addRow("", c); checks.append(c)
        def update_custom_state(enabled):
            for check in checks: check.setEnabled(enabled)
        custom.toggled.connect(update_custom_state)
        update_custom_state(custom.isChecked())
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel); buttons.accepted.connect(dialog.accept); buttons.rejected.connect(dialog.reject); form.addRow(buttons)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            custom_value = tuple(c.isChecked() for c in checks) if custom.isChecked() else None
            self._advanced.update(ownerPass=owner.text(), bookmarks=bookmarks.isChecked(), dpiSource=dpi.currentData(), fixedDpi=fixed.value(), margin=margin.value(), customPermissions=custom_value)
            self.permission.setEnabled(custom_value is None)

    def on_event(self, event):
        if not isinstance(event, dict): return
        if self.active_task_id is not None and event.get("_task_id") != self.active_task_id: return
        kind = event.get("type")
        if kind == "list":
            self.items = [dict(x, enabled=True, rotation=0, mirror=0) for x in event.get("items", [])]; self.original_items = copy.deepcopy(self.items); self.populate_table(); self.progress.setValue(0); self._status(self.tr("list_ok").format(len(self.items))); self._append_event("list_ok", len(self.items)); self.update_details()
        elif kind == "progress": self.progress.setValue(int(event.get("percent", 0))); self._status(self.event_text(event))
        elif kind == "log": self._append_log(self.event_text(event), event)
        elif kind == "report": self._append_event("log_report", event.get("path", "")); self._status(self.tr("log_report").format(event.get("path", "")), "#d97706")
        elif kind == "thumb":
            req = self._thumb_request
            if not req or req[0] != self._thumb_sequence: return
            row = req[1]; pix = QPixmap(event.get("file", "")); cell = self._preview_cells.get(row)
            if cell and not pix.isNull():
                self._preview_files[row] = str(event.get("file", ""))
                cell.setPixmap(pix.scaled(cell.size(), Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
            if 0 <= row < len(self.items): self.items[row]["width"] = event.get("width", 0); self.items[row]["height"] = event.get("height", 0)
            self.update_details()
        elif kind == "result":
            self._build_succeeded = True; self.result_path = str(event.get("path", "")); self.progress.setValue(100); self.show_result_button.setEnabled(True); self.reveal_result_button.setEnabled(True); self._status(self.tr("done").format(event.get("pages", 0), event.get("sizeText", ""), event.get("elapsed", "")), "#15803d")
            self._append_event("done", event.get("pages", 0), event.get("sizeText", ""), event.get("elapsed", ""))
        elif kind == "error": self._last_error = self.event_text(event); self._status(self._last_error, "#dc2626"); self._append_log(self._last_error, event)

    def on_finished(self, code, task_id):
        if self.active_task_id != task_id: return
        self.active_task_id = None
        if self.job_kind == "thumb":
            if not self.preview_enabled:
                self._stop_preview_jobs()
            if self._preview_queue: self._start_next_thumbnail()
            elif self._pending_preview_rows: rows = self._pending_preview_rows; self._pending_preview_rows = None; self.start_preview(rows)
            return
        if self.job_kind == "list":
            if code != 0 and self._last_error: self._status(self._last_error, "#dc2626")
            self.job_kind = ""; return
        if self.job_kind == "build":
            self.generate_button.setEnabled(True); self.cancel_button.setEnabled(False)
            if self._cancel_requested: self._status(self.tr("cancelled"), "#d97706")
            elif code != 0 and self._last_error: self._status(self._last_error, "#dc2626")
            elif code != 0: self._status(self.tr("failed").format(code), "#dc2626")
            if self._queue_current is not None:
                self._queue_current["status"] = "cancelled" if self._cancel_requested else ("done" if code == 0 and self._build_succeeded else "failed")
                self._queue_current["detail"] = self.tr("queue_cancelled" if self._cancel_requested else ("queue_done" if code == 0 and self._build_succeeded else "queue_failed"))
                self.refresh_queue_dialog()
            self.job_kind = ""
            if self.queue_running and not self._cancel_requested: self.run_next_queue()
            elif self.queue_running and not any(spec.get("status") == "waiting" for spec in self.queue_specs): self.queue_running = False
            if not self._cancel_requested and self.preview_enabled and self._selected_rows():
                QTimer.singleShot(0, lambda: self.start_preview(self._selected_rows()))

    def show_result(self):
        if self.result_path: QDesktopServices.openUrl(QUrl.fromLocalFile(self.result_path))

    def reveal_result(self):
        if not self.result_path: return
        if sys.platform == "win32":
            try: subprocess.Popen(["explorer", "/select,", self.result_path])
            except OSError: pass
        else: QDesktopServices.openUrl(QUrl.fromLocalFile(str(Path(self.result_path).parent)))

    def add_to_queue(self):
        args = self.build_args()
        if not args: return
        spec = {"args": args, "secrets": {"archivePass": self.archive_pass.text(), "pdfPass": self.pdf_pass.text(), "ownerPass": self._advanced.get("ownerPass", "")}, "out": self.output.text().strip(), "status": "waiting", "detail": ""}; self.queue_specs.append(spec); self._status(self.tr("queue_added").format(spec["out"]), "#15803d"); self._append_event("queue_added", spec["out"]); self.refresh_queue_dialog()
        if self.queue_running and not self._active(): self.run_next_queue()

    def show_queue(self):
        if getattr(self, "queue_dialog", None) and self.queue_dialog.isVisible(): self.queue_dialog.raise_(); return
        dialog = QDialog(self); dialog.setWindowTitle(self.tr("queue_dialog")); dialog.resize(620, 360); layout = QVBoxLayout(dialog); self.queue_list = QListWidget(); layout.addWidget(self.queue_list)
        row = QHBoxLayout(); start = QPushButton(self.tr("queue_start")); remove = QPushButton(self.tr("queue_remove")); clear = QPushButton(self.tr("queue_clear")); row.addWidget(start); row.addWidget(remove); row.addWidget(clear); row.addStretch(1); layout.addLayout(row)
        start.clicked.connect(self.start_queue); remove.clicked.connect(self.remove_queue_item); clear.clicked.connect(self.clear_queue); self.queue_dialog = dialog; self.refresh_queue_dialog(); dialog.show()

    def refresh_queue_dialog(self):
        if not getattr(self, "queue_list", None): return
        self.queue_list.clear()
        labels = {"waiting": "queue_waiting", "running": "queue_running", "done": "queue_done", "failed": "queue_failed", "cancelled": "queue_cancelled"}
        for spec in self.queue_specs:
            label = self.tr(labels.get(spec.get("status", "waiting"), "queue_waiting"))
            self.queue_list.addItem(f"{label} · {spec['out']}")

    def start_queue(self):
        if not self.queue_specs: self._status(self.tr("queue_empty")); return
        self.queue_running = True; self.run_next_queue()

    def run_next_queue(self):
        if self._active() or not self.queue_running: return
        waiting = next((spec for spec in self.queue_specs if spec.get("status") == "waiting"), None)
        if waiting is None:
            self.queue_running = False; self._status(self.tr("queue_done"), "#15803d"); self.refresh_queue_dialog(); return
        self._queue_current = waiting; self._queue_current["status"] = "running"; self.refresh_queue_dialog(); self._start_build(self._queue_current["args"], self._queue_current["secrets"], queued=True)

    def remove_queue_item(self):
        row = self.queue_list.currentRow() if getattr(self, "queue_list", None) else -1
        if row >= 0 and row < len(self.queue_specs) and self.queue_specs[row].get("status") != "running": self.queue_specs.pop(row); self.refresh_queue_dialog()

    def clear_queue(self): self.queue_specs = [spec for spec in self.queue_specs if spec.get("status") in {"waiting", "running"}]; self.refresh_queue_dialog()

    def about(self): QMessageBox.about(self, self.tr("about_title"), f"{self.tr('app_title')}\n\nv{VERSION}\n\n{self.tr('about_text')}\n\n{resolve_helper(None)}")

    def dragEnterEvent(self, event):
        if any(u.isLocalFile() for u in event.mimeData().urls()): event.acceptProposedAction()
        else: event.ignore()

    def dropEvent(self, event):
        for url in event.mimeData().urls():
            if url.isLocalFile(): self.set_source(url.toLocalFile()); event.acceptProposedAction(); return
        event.ignore()

    def closeEvent(self, event):
        if self._active(): self.client.terminate()
        self.save_layout(); shutil.rmtree(self.preview_dir, ignore_errors=True); event.accept()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        for row, path in self._preview_files.items():
            cell = self._preview_cells.get(row)
            pix = QPixmap(path)
            if cell and not pix.isNull():
                cell.setPixmap(pix.scaled(cell.size(), Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))


def main():
    app = QApplication(sys.argv); app.setApplicationName(APP_ID); app.setOrganizationName("BorisKP")
    icon = _resource_path("assets/ImageToSecurePDF.ico")
    if icon.exists(): app.setWindowIcon(QIcon(str(icon)))
    window = MainWindow(); window.show(); return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
