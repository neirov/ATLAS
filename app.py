import sys
import os
import json
import shutil
import zipfile
import tempfile
import threading
import subprocess
import ctypes
import traceback
from ctypes import wintypes
from pathlib import Path
from datetime import datetime

from PySide6.QtCore import Qt, QPoint, QRect, QTimer, Signal, QObject, QSize, QPropertyAnimation, QEasingCurve, QAbstractNativeEventFilter
from PySide6.QtGui import (
    QColor, QPainter, QPen, QBrush, QFont, QIcon, QAction, QCursor,
    QLinearGradient, QRadialGradient, QPainterPath, QConicalGradient
)
from PySide6.QtWidgets import (
    QApplication, QWidget, QDialog, QMainWindow, QSystemTrayIcon, QMenu,
    QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QFrame, QStackedWidget,
    QLineEdit, QComboBox, QListWidget, QListWidgetItem, QFileDialog,
    QMessageBox, QCheckBox, QTabWidget, QColorDialog, QFormLayout,
    QSpinBox, QScrollArea, QProgressBar, QGraphicsDropShadowEffect
)

APP_NAME = "ATLAS"
APP_DIR = Path(os.getenv("APPDATA", str(Path.home()))) / "ATLAS"
STORAGE_DIR = APP_DIR / "storage"
CONFIG_PATH = APP_DIR / "config.json"
APP_DIR.mkdir(parents=True, exist_ok=True)
STORAGE_DIR.mkdir(parents=True, exist_ok=True)

LOG_PATH = APP_DIR / "atlas.log"

def log_error(message):
    try:
        with LOG_PATH.open("a", encoding="utf-8") as f:
            f.write(f"\n[{datetime.now():%Y-%m-%d %H:%M:%S}] {message}\n")
    except Exception:
        pass

DEFAULT_CONFIG = {
    "hotkey": "ctrl+space",
    "accent": "#F47B20",
    "background": "#111827",
    "items": [
        {"name": "Конвертации", "kind": "converter", "icon": "⇄", "enabled": True},
        {"name": "Хранилище", "kind": "storage", "icon": "▤", "enabled": True},
        {"name": "Настройки", "kind": "dashboard", "icon": "⚙", "enabled": True}
    ]
}

def load_config():
    try:
        data = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
        merged = DEFAULT_CONFIG.copy()
        merged.update(data)
        if not isinstance(merged.get("items"), list):
            merged["items"] = DEFAULT_CONFIG["items"]
        return merged
    except Exception:
        return DEFAULT_CONFIG.copy()

def save_config(config):
    CONFIG_PATH.write_text(json.dumps(config, ensure_ascii=False, indent=2), encoding="utf-8")

def human_size(size):
    value = float(size)
    for unit in ("Б", "КБ", "МБ", "ГБ", "ТБ"):
        if value < 1024 or unit == "ТБ":
            return f"{value:.1f} {unit}" if unit != "Б" else f"{int(value)} Б"
        value /= 1024
    return str(size)

def make_icon(color="#F47B20"):
    from PySide6.QtGui import QPixmap
    pix = QPixmap(64, 64)
    pix.fill(Qt.transparent)
    p = QPainter(pix)
    p.setRenderHint(QPainter.Antialiasing)
    p.setBrush(QColor("#111827"))
    p.setPen(QPen(QColor(color), 3))
    p.drawEllipse(5, 5, 54, 54)
    p.setPen(QColor(color))
    p.setFont(QFont("Segoe UI", 27, QFont.Bold))
    p.drawText(pix.rect(), Qt.AlignCenter, "A")
    p.end()
    return QIcon(pix)

class DropFrame(QFrame):
    filesDropped = Signal(list)
    def __init__(self, title, subtitle="Перетащите файлы сюда или нажмите для выбора", parent=None):
        super().__init__(parent)
        self.setAcceptDrops(True)
        self.setObjectName("dropFrame")
        self.setMinimumHeight(145)
        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignCenter)
        self.symbol = QLabel("＋")
        self.symbol.setObjectName("dropSymbol")
        self.symbol.setAlignment(Qt.AlignCenter)
        self.title = QLabel(title)
        self.title.setObjectName("dropTitle")
        self.title.setAlignment(Qt.AlignCenter)
        self.sub = QLabel(subtitle)
        self.sub.setObjectName("muted")
        self.sub.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.symbol)
        layout.addWidget(self.title)
        layout.addWidget(self.sub)
    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
            self.setProperty("active", True)
            self.style().unpolish(self); self.style().polish(self)
    def dragLeaveEvent(self, event):
        self.setProperty("active", False)
        self.style().unpolish(self); self.style().polish(self)
    def dropEvent(self, event):
        paths = [u.toLocalFile() for u in event.mimeData().urls() if u.isLocalFile()]
        self.filesDropped.emit(paths)
        self.setProperty("active", False)
        self.style().unpolish(self); self.style().polish(self)
    def mousePressEvent(self, event):
        paths, _ = QFileDialog.getOpenFileNames(self, "Выберите файлы")
        if paths:
            self.filesDropped.emit(paths)

class AnimatedDialog(QDialog):
    """Lightweight fade transition shared by all ATLAS windows."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self._fade = QPropertyAnimation(self, b"windowOpacity", self)
        self._fade.setDuration(170)
        self._fade.setEasingCurve(QEasingCurve.OutCubic)
        self._closing = False
        self._allow_close = False

    def showEvent(self, event):
        self._closing = False
        self._allow_close = False
        self.setWindowOpacity(0.0)
        super().showEvent(event)
        self._fade.stop()
        self._fade.setStartValue(0.0)
        self._fade.setEndValue(1.0)
        self._fade.start()

    def closeEvent(self, event):
        if self._allow_close:
            super().closeEvent(event)
            return
        if self._closing:
            event.ignore()
            return
        self._closing = True
        event.ignore()
        self._fade.stop()
        self._fade.setStartValue(self.windowOpacity())
        self._fade.setEndValue(0.0)
        self._fade.finished.connect(self._finish_close)
        self._fade.start()

    def _finish_close(self):
        try:
            self._fade.finished.disconnect(self._finish_close)
        except (RuntimeError, TypeError):
            pass
        self._allow_close = True
        self.close()


class ConverterDialog(AnimatedDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("ATLAS · Конвертации")
        self.setMinimumSize(590, 490)
        self.setModal(False)
        self.files = []
        root = QVBoxLayout(self)
        root.setContentsMargins(26, 24, 26, 24)
        root.setSpacing(16)
        heading = QLabel("Конвертации")
        heading.setObjectName("heading")
        root.addWidget(heading)
        desc = QLabel("Преобразуйте файл в другой формат без простого переименования расширения.")
        desc.setObjectName("muted")
        root.addWidget(desc)
        self.drop = DropFrame("Перетащите файл для конвертации")
        self.drop.filesDropped.connect(self.add_files)
        root.addWidget(self.drop)
        row = QHBoxLayout()
        row.addWidget(QLabel("Исходный файл"))
        self.file_label = QLabel("Файл не выбран")
        self.file_label.setObjectName("muted")
        row.addWidget(self.file_label, 1)
        root.addLayout(row)
        row2 = QHBoxLayout()
        row2.addWidget(QLabel("Формат результата"))
        self.format_box = QComboBox()
        self.format_box.addItems(["Автоматически", "ZIP", "7Z", "JSON", "TXT"])
        row2.addWidget(self.format_box, 1)
        root.addLayout(row2)
        self.convert_btn = QPushButton("Преобразовать файл  →")
        self.convert_btn.setObjectName("primary")
        self.convert_btn.clicked.connect(self.convert)
        root.addWidget(self.convert_btn)
        self.status = QLabel("Результат будет сохранён рядом с исходным файлом с префиксом atlas_.")
        self.status.setObjectName("muted")
        self.status.setWordWrap(True)
        root.addWidget(self.status)
        root.addStretch()
        self.setAcceptDrops(True)

    def add_files(self, paths):
        valid = [Path(p) for p in paths if Path(p).is_file()]
        if not valid:
            return
        self.files = [valid[0]]
        self.file_label.setText(valid[0].name)
        self.file_label.setToolTip(str(valid[0]))
        self.status.setText("Файл готов к обработке. Выберите целевой формат.")

    def target_for(self, src, requested):
        ext = src.suffix.lower()
        if requested != "Автоматически":
            return requested.lower()
        if ext == ".zip": return "7z"
        if ext == ".7z": return "zip"
        if ext in (".txt", ".md", ".csv"): return "json"
        if ext == ".json": return "txt"
        return ""

    def convert(self):
        if not self.files:
            QMessageBox.information(self, "ATLAS", "Сначала добавьте файл.")
            return
        src = self.files[0]
        target = self.target_for(src, self.format_box.currentText())
        if not target:
            QMessageBox.warning(self, "Формат не поддерживается",
                "Поддерживаются ZIP ↔ 7Z, TXT/MD/CSV → JSON и JSON → TXT. "
                "Для других форматов нужен отдельный конвертер.")
            return
        try:
            out = src.with_name("atlas_" + src.stem + "." + target)
            if out.exists():
                stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                out = src.with_name(f"atlas_{src.stem}_{stamp}.{target}")
            ext = src.suffix.lower()
            if target == "7z" and ext == ".zip":
                import py7zr
                with tempfile.TemporaryDirectory() as tmp:
                    with zipfile.ZipFile(src, "r") as zf:
                        zf.extractall(tmp)
                    with py7zr.SevenZipFile(out, "w") as archive:
                        archive.writeall(tmp, arcname="")
            elif target == "zip" and ext == ".7z":
                import py7zr
                with tempfile.TemporaryDirectory() as tmp:
                    with py7zr.SevenZipFile(src, "r") as archive:
                        archive.extractall(path=tmp)
                    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zf:
                        for path in Path(tmp).rglob("*"):
                            if path.is_file():
                                zf.write(path, path.relative_to(tmp))
            elif target == "json" and ext in (".txt", ".md", ".csv"):
                text = src.read_text(encoding="utf-8-sig")
                payload = {"source_file": src.name, "content": text}
                out.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
            elif target == "txt" and ext == ".json":
                data = json.loads(src.read_text(encoding="utf-8-sig"))
                if isinstance(data, dict) and "content" in data:
                    content = data["content"]
                    if not isinstance(content, str):
                        content = json.dumps(content, ensure_ascii=False, indent=2)
                else:
                    content = json.dumps(data, ensure_ascii=False, indent=2)
                out.write_text(content, encoding="utf-8")
            else:
                raise ValueError(f"Нельзя преобразовать {ext} в .{target} этим модулем.")
            self.status.setText(f"Готово: {out.name} · {human_size(out.stat().st_size)}")
            QMessageBox.information(self, "Конвертация завершена", f"Файл сохранён:\n{out}")
        except ImportError:
            QMessageBox.critical(self, "Не хватает библиотеки",
                "Для конвертации ZIP ↔ 7Z требуется дополнительная библиотека py7zr.\n"
                "На Python 3.15 она может требовать Microsoft C++ Build Tools.\n"
                "Остальные функции конвертации доступны без неё.")
        except Exception as exc:
            QMessageBox.critical(self, "Ошибка конвертации", str(exc))

class StorageDialog(AnimatedDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("ATLAS · Хранилище")
        self.setMinimumSize(650, 540)
        self.setModal(False)
        root = QVBoxLayout(self)
        root.setContentsMargins(26, 24, 26, 24)
        root.setSpacing(14)
        top = QHBoxLayout()
        title = QLabel("Хранилище")
        title.setObjectName("heading")
        top.addWidget(title)
        top.addStretch()
        self.count = QLabel("")
        self.count.setObjectName("pill")
        top.addWidget(self.count)
        root.addLayout(top)
        root.addWidget(QLabel("Временная полка для файлов и материалов. Файлы копируются в папку ATLAS, оригиналы не перемещаются."), 0)
        self.drop = DropFrame("Бросьте сюда файлы", "Они появятся на полке и останутся доступными после перезапуска")
        self.drop.filesDropped.connect(self.add_files)
        root.addWidget(self.drop)
        actions = QHBoxLayout()
        add = QPushButton("＋ Добавить файлы")
        add.clicked.connect(self.pick_files)
        clear = QPushButton("Очистить полку")
        clear.setObjectName("subtle")
        clear.clicked.connect(self.clear_storage)
        actions.addWidget(add); actions.addStretch(); actions.addWidget(clear)
        root.addLayout(actions)
        self.list = QListWidget()
        self.list.setSpacing(5)
        root.addWidget(self.list, 1)
        bottom = QHBoxLayout()
        self.open_folder = QPushButton("Открыть папку хранилища")
        self.open_folder.clicked.connect(lambda: os.startfile(str(STORAGE_DIR)))
        bottom.addWidget(self.open_folder)
        bottom.addStretch()
        remove = QPushButton("Удалить выбранное")
        remove.setObjectName("subtle")
        remove.clicked.connect(self.remove_selected)
        bottom.addWidget(remove)
        root.addLayout(bottom)
        self.refresh()

    def pick_files(self):
        paths, _ = QFileDialog.getOpenFileNames(self, "Добавить в хранилище")
        if paths: self.add_files(paths)

    def add_files(self, paths):
        added = 0
        for raw in paths:
            src = Path(raw)
            if not src.is_file(): continue
            stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
            dest = STORAGE_DIR / f"{stamp}_{src.name}"
            try:
                shutil.copy2(src, dest)
                added += 1
            except Exception as exc:
                QMessageBox.warning(self, "Не удалось добавить файл", f"{src.name}\n{exc}")
        self.refresh()
        if added:
            self.count.setText(f"+{added} добавлено")

    def refresh(self):
        self.list.clear()
        files = sorted([p for p in STORAGE_DIR.iterdir() if p.is_file()], key=lambda p: p.stat().st_mtime, reverse=True)
        for path in files:
            item = QListWidgetItem(f"  ◈   {path.name}\n       {human_size(path.stat().st_size)}  ·  {datetime.fromtimestamp(path.stat().st_mtime):%d.%m.%Y %H:%M}")
            item.setData(Qt.UserRole, str(path))
            item.setSizeHint(QSize(100, 57))
            self.list.addItem(item)
        self.count.setText(f"{len(files)} объектов")

    def remove_selected(self):
        item = self.list.currentItem()
        if not item: return
        path = Path(item.data(Qt.UserRole))
        try: path.unlink()
        except Exception as exc: QMessageBox.warning(self, "Ошибка", str(exc))
        self.refresh()

    def clear_storage(self):
        if QMessageBox.question(self, "Очистить хранилище", "Удалить все файлы с полки?") != QMessageBox.Yes:
            return
        for p in STORAGE_DIR.iterdir():
            if p.is_file():
                try: p.unlink()
                except OSError: pass
        self.refresh()

class RadialMenu(QWidget):
    selected = Signal(str)
    SIZE = 340
    CENTER = 170
    OUTER = 151
    INNER = 50

    def __init__(self, config, parent=None):
        super().__init__(parent, Qt.Tool | Qt.FramelessWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setFixedSize(self.SIZE, self.SIZE)
        self.setMouseTracking(True)
        self.config = config
        self.hover = -1
        self.buttons = []
        self.anim = QPropertyAnimation(self, b"windowOpacity")
        self.anim.setDuration(170)
        self.anim.setEasingCurve(QEasingCurve.OutCubic)
        self._closing = False
        # One permanent completion handler avoids duplicate/disconnect warnings.
        self.anim.finished.connect(self._hide_after_fade)

    def build_buttons(self):
        self.buttons = [x for x in self.config.get("items", []) if x.get("enabled", True)]

    def show_at_cursor(self):
        self.build_buttons()
        # Show in the center of the screen currently containing the pointer.
        # Unlike the previous implementation, the menu is never anchored to the cursor.
        screen = QApplication.screenAt(QCursor.pos()) or QApplication.primaryScreen()
        geo = screen.availableGeometry() if screen else QApplication.primaryScreen().availableGeometry()
        x = geo.left() + (geo.width() - self.SIZE) // 2
        y = geo.top() + (geo.height() - self.SIZE) // 2
        self.move(x, y)
        self.hover = -1
        self._closing = False
        self.anim.stop()
        self.setWindowOpacity(0)
        self.show()
        self.raise_()
        self.activateWindow()
        self.anim.setStartValue(0.0)
        self.anim.setEndValue(1.0)
        self.anim.start()

    def fade_close(self):
        if self._closing or not self.isVisible():
            return
        self._closing = True
        self.anim.stop()
        self.anim.setStartValue(self.windowOpacity())
        self.anim.setEndValue(0.0)
        self.anim.start()

    def _hide_after_fade(self):
        # The same animation also runs when the menu appears. Only hide it
        # after a fade-out was explicitly requested.
        if not self._closing:
            return
        self.hide()
        self._closing = False

    def closeEvent(self, event):
        if self._closing:
            event.ignore()
            return
        event.ignore()
        self.fade_close()

    def sector_path(self, start_deg, end_deg):
        import math
        path = QPainterPath()
        c = self.CENTER
        outer, inner = self.OUTER, self.INNER
        def point(r, deg):
            a = math.radians(deg)
            return QPoint(int(c + math.cos(a)*r), int(c + math.sin(a)*r))
        path.moveTo(point(outer, start_deg))
        steps = max(8, int((end_deg-start_deg)/4))
        for j in range(1, steps+1):
            path.lineTo(point(outer, start_deg+(end_deg-start_deg)*j/steps))
        for j in range(steps, -1, -1):
            path.lineTo(point(inner, start_deg+(end_deg-start_deg)*j/steps))
        path.closeSubpath()
        return path

    def paintEvent(self, event):
        import math
        p = QPainter(self)
        try:
            p.setRenderHint(QPainter.Antialiasing)
            c = self.CENTER
            accent = QColor(self.config.get("accent", "#F47B20"))
            n = len(self.buttons)

            # Soft ambient glow behind the wheel.
            glow = QRadialGradient(c, c, self.OUTER + 24)
            glow.setColorAt(0.0, QColor(67, 34, 91, 48))
            glow.setColorAt(0.72, QColor(31, 18, 49, 25))
            glow.setColorAt(1.0, QColor(8, 7, 13, 0))
            p.setPen(Qt.NoPen)
            p.setBrush(glow)
            p.drawEllipse(5, 5, self.SIZE-10, self.SIZE-10)

            if n:
                step = 360.0 / n
                for i, item in enumerate(self.buttons):
                    start = -90 + i*step + 2.4
                    end = -90 + (i+1)*step - 2.4
                    active = i == self.hover
                    path = self.sector_path(start, end)
                    mid = math.radians((start + end) / 2)

                    # Deep charcoal/plum sector with a subtle directional gradient.
                    grad = QLinearGradient(0, 0, self.SIZE, self.SIZE)
                    if active:
                        grad.setColorAt(0.0, QColor(83, 43, 62, 248))
                        grad.setColorAt(1.0, QColor(39, 24, 55, 246))
                    else:
                        grad.setColorAt(0.0, QColor(20, 17, 29, 246))
                        grad.setColorAt(1.0, QColor(13, 13, 21, 244))
                    p.setBrush(grad)
                    edge = QColor(accent.red(), accent.green(), accent.blue(), 220 if active else 95)
                    p.setPen(QPen(edge if active else QColor(139, 119, 157, 90), 1.7 if active else 1.15))
                    p.drawPath(path)

                    # Warm highlight on the active slice.
                    if active:
                        halo = QRadialGradient(float(c + math.cos(mid)*82), float(c + math.sin(mid)*82), 76)
                        halo.setColorAt(0, QColor(255, 139, 55, 70))
                        halo.setColorAt(1, QColor(255, 139, 55, 0))
                        p.save()
                        p.setClipPath(path)
                        p.setPen(Qt.NoPen)
                        p.setBrush(halo)
                        p.drawEllipse(c-self.OUTER, c-self.OUTER, self.OUTER*2, self.OUTER*2)
                        p.restore()
                        p.setBrush(grad)
                        p.setPen(QPen(edge, 1.7))
                        p.drawPath(path)

                    r = 94
                    x = c + math.cos(mid) * r
                    y = c + math.sin(mid) * r
                    icon_rect = QRect(int(x-27), int(y-31), 54, 38)
                    label_rect = QRect(int(x-61), int(y+8), 122, 30)
                    p.setPen(QColor("#FFF7F0" if active else "#E7E0EC"))
                    p.setFont(QFont("Segoe UI Symbol", 22 if active else 20))
                    p.drawText(icon_rect, Qt.AlignCenter, item.get("icon", "•"))
                    p.setPen(QColor("#FFB36F" if active else "#C9C0D1"))
                    p.setFont(QFont("Segoe UI", 8, QFont.DemiBold))
                    p.drawText(label_rect, Qt.AlignHCenter | Qt.AlignTop, item.get("name", "Раздел"))

            # Outer fine ring and small warm marker at twelve o'clock.
            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(QColor(160, 137, 176, 75), 1.0))
            p.drawEllipse(c-self.OUTER-3, c-self.OUTER-3, (self.OUTER+3)*2, (self.OUTER+3)*2)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(accent.red(), accent.green(), accent.blue(), 225))
            p.drawEllipse(c-3, c-self.OUTER-5, 6, 6)

            # Layered center hub.
            p.setBrush(QColor(8, 8, 14, 250))
            p.setPen(QPen(QColor(125, 86, 145, 190), 1.4))
            p.drawEllipse(c-47, c-47, 94, 94)
            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(QColor(accent.red(), accent.green(), accent.blue(), 190), 1.0))
            p.drawEllipse(c-40, c-40, 80, 80)
            p.setPen(QColor("#F8F1FA"))
            p.setFont(QFont("Segoe UI", 10, QFont.Bold))
            p.drawText(QRect(c-38, c-13, 76, 25), Qt.AlignCenter, "ATLAS")
            p.setPen(QColor("#9F91AA"))
            p.setFont(QFont("Segoe UI", 6, QFont.DemiBold))
            p.drawText(QRect(c-38, c+10, 76, 14), Qt.AlignCenter, "QUICK ACCESS")
        finally:
            p.end()

    def hit_test(self, pos):
        import math
        dx, dy = pos.x()-self.CENTER, pos.y()-self.CENTER
        radius = math.hypot(dx, dy)
        n = len(self.buttons)
        if not n or radius < self.INNER or radius > self.OUTER:
            return -1
        angle = (math.degrees(math.atan2(dy, dx)) + 90) % 360
        idx = int(angle / (360.0/n))
        return idx if 0 <= idx < n else -1

    def mouseMoveEvent(self, event):
        idx = self.hit_test(event.position().toPoint())
        if idx != self.hover:
            self.hover = idx
            self.update()

    def mousePressEvent(self, event):
        idx = self.hit_test(event.position().toPoint())
        if idx >= 0:
            self.selected.emit(self.buttons[idx].get("kind", ""))
        self.fade_close()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape:
            self.fade_close()

    def focusOutEvent(self, event):
        self.fade_close()


class HotkeyCapture(QLineEdit):
    """Captures a physical key and stores its Windows VK token separately from its label."""
    def __init__(self, value="", parent=None):
        super().__init__(parent)
        self.setReadOnly(True)
        self.setFocusPolicy(Qt.StrongFocus)
        self._armed = False
        self._hotkey_value = value or ""
        self.setCursor(Qt.PointingHandCursor)
        self.setPlaceholderText("Нажмите, чтобы назначить комбинацию")
        self.setToolTip("Нажмите на поле: старый бинд будет очищен. Затем нажмите новую комбинацию.")
        self.setText(self._format_value(self._hotkey_value))

    @staticmethod
    def _format_key(vk):
        fixed = {
            0x08: "Backspace", 0x09: "Tab", 0x0D: "Enter", 0x1B: "Esc",
            0x20: "Space", 0x21: "Page Up", 0x22: "Page Down", 0x23: "End",
            0x24: "Home", 0x25: "←", 0x26: "↑", 0x27: "→", 0x28: "↓",
            0x2C: "Print Screen", 0x2D: "Insert", 0x2E: "Delete",
            0x13: "Pause", 0x14: "Caps Lock", 0x90: "Num Lock", 0x91: "Scroll Lock",
            0x6A: "Num *", 0x6B: "Num +", 0x6D: "Num −", 0x6E: "Num .", 0x6F: "Num /",
            0xBA: ";", 0xBB: "=", 0xBC: ",", 0xBD: "-", 0xBE: ".",
            0xBF: "/", 0xC0: "`", 0xDB: "[", 0xDC: "\\", 0xDD: "]", 0xDE: "'",
            0xA0: "Левый Shift", 0xA1: "Правый Shift", 0xA2: "Левый Ctrl",
            0xA3: "Правый Ctrl", 0xA4: "Левый Alt", 0xA5: "Правый Alt",
        }
        if vk in fixed:
            return fixed[vk]
        if 0x41 <= vk <= 0x5A:
            return chr(vk)
        if 0x30 <= vk <= 0x39:
            return chr(vk)
        if 0x70 <= vk <= 0x87:
            return f"F{vk - 0x70 + 1}"
        if 0x60 <= vk <= 0x69:
            return f"Num {vk - 0x60}"
        return f"Клавиша {vk:02X}"

    @staticmethod
    def _token_from_vk(vk):
        """Return a readable, layout-neutral token for a Windows virtual key."""
        if 0x41 <= vk <= 0x5A:
            return chr(vk).lower()
        if 0x30 <= vk <= 0x39:
            return chr(vk)
        if 0x70 <= vk <= 0x87:
            return f"f{vk - 0x70 + 1}"
        if 0x60 <= vk <= 0x69:
            return f"numpad{vk - 0x60}"
        names = {
            0x08:"backspace", 0x09:"tab", 0x0D:"enter", 0x1B:"esc", 0x20:"space",
            0x21:"pageup", 0x22:"pagedown", 0x23:"end", 0x24:"home",
            0x25:"left", 0x26:"up", 0x27:"right", 0x28:"down",
            0x2C:"printscreen", 0x2D:"insert", 0x2E:"delete", 0x13:"pause",
            0x14:"capslock", 0x90:"numlock", 0x91:"scrolllock",
            0x6A:"numpadmultiply", 0x6B:"numpadplus", 0x6D:"numpadminus", 0x6E:"numpaddecimal", 0x6F:"numpaddivide",
            0xBA:"semicolon", 0xBB:"equal", 0xBC:"comma", 0xBD:"minus",
            0xBE:"period", 0xBF:"slash", 0xC0:"grave", 0xDB:"leftbracket",
            0xDC:"backslash", 0xDD:"rightbracket", 0xDE:"apostrophe",
        }
        return names.get(vk, f"key{vk:02x}")

    @classmethod
    def _format_value(cls, value):
        if not value:
            return ""
        parts = [part.strip().lower() for part in value.split("+") if part.strip()]
        aliases = {"ctrl": "Ctrl", "control": "Ctrl", "alt": "Alt", "shift": "Shift",
                   "win": "Win", "windows": "Win"}
        names = {
            "space":"Space", "tab":"Tab", "enter":"Enter", "esc":"Esc", "escape":"Esc",
            "insert":"Insert", "delete":"Delete", "home":"Home", "end":"End",
            "backspace":"Backspace", "pageup":"Page Up", "pagedown":"Page Down",
            "left":"←", "up":"↑", "right":"→", "down":"↓", "printscreen":"Print Screen",
            "pause":"Pause", "capslock":"Caps Lock", "numlock":"Num Lock", "scrolllock":"Scroll Lock",
            "semicolon":";", "equal":"=", "comma":",", "minus":"-", "period":".",
            "slash":"/", "grave":"`", "leftbracket":"[", "backslash":"\\",
            "rightbracket":"]", "apostrophe":"'", "numpadmultiply":"Num *", "numpadplus":"Num +",
            "numpadminus":"Num −", "numpaddecimal":"Num .", "numpaddivide":"Num /",
        }
        labels = []
        for part in parts:
            if part in aliases:
                labels.append(aliases[part])
            elif part.startswith("vk_"):
                # Read old configurations, but never expose vk_N to the user.
                try:
                    vk = int(part[3:], 16)
                    token = cls._token_from_vk(vk)
                    labels.append(names.get(token, token.upper() if len(token) == 1 or token.startswith("f") else token.title()))
                except ValueError:
                    labels.append("Неизвестная клавиша")
            elif part in names:
                labels.append(names[part])
            elif len(part) == 1 and part.isascii() and part.isalnum():
                labels.append(part.upper())
            elif part.startswith("f") and part[1:].isdigit():
                labels.append(part.upper())
            elif part.startswith("numpad") and part[6:].isdigit():
                labels.append("Num " + part[6:])
            elif part.startswith("key") and len(part) == 5:
                labels.append("Клавиша " + part[3:].upper())
            else:
                labels.append(part.upper())
        return "  +  ".join(labels)

    @staticmethod
    def _physical_vk(event):
        """Map the hardware scan code through the US layout to get a layout-neutral VK."""
        try:
            scan = int(event.nativeScanCode())
        except (AttributeError, TypeError, ValueError):
            scan = 0
        if scan and sys.platform == "win32":
            try:
                user32 = ctypes.windll.user32
                user32.LoadKeyboardLayoutW.argtypes = [wintypes.LPCWSTR, wintypes.UINT]
                user32.LoadKeyboardLayoutW.restype = ctypes.c_void_p
                user32.MapVirtualKeyExW.argtypes = [wintypes.UINT, wintypes.UINT, ctypes.c_void_p]
                user32.MapVirtualKeyExW.restype = wintypes.UINT
                hkl = user32.LoadKeyboardLayoutW("00000409", 0x00000080)  # US layout, KLF_NOTELLSHELL
                vk = int(user32.MapVirtualKeyExW(scan, 3, hkl))  # MAPVK_VSC_TO_VK_EX
                if vk:
                    return vk
            except Exception as exc:
                log_error("Physical scan-code mapping failed: " + repr(exc))
        try:
            return int(event.nativeVirtualKey())
        except (AttributeError, TypeError, ValueError):
            return 0

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.setFocus(Qt.MouseFocusReason)
            self._armed = True
            self._hotkey_value = ""  # Clear the previous binding before waiting for a new key.
            self.clear()
            self.setPlaceholderText("ОЖИДАНИЕ НОВОЙ КЛАВИШИ…")
            event.accept()
            return
        super().mousePressEvent(event)

    def focusOutEvent(self, event):
        self._armed = False
        self.setPlaceholderText("Нажмите, чтобы назначить комбинацию")
        super().focusOutEvent(event)

    def keyPressEvent(self, event):
        if not self._armed:
            event.accept()
            return
        key = event.key()
        if key in (Qt.Key_Control, Qt.Key_Shift, Qt.Key_Alt, Qt.Key_Meta, Qt.Key_AltGr):
            return
        vk = self._physical_vk(event)
        if not vk:
            return
        mods = event.modifiers()
        parts = []
        if mods & Qt.ControlModifier: parts.append("ctrl")
        if mods & Qt.AltModifier: parts.append("alt")
        if mods & Qt.ShiftModifier: parts.append("shift")
        if mods & Qt.MetaModifier: parts.append("win")
        if not parts:
            # RegisterHotKey without a modifier would globally intercept ordinary typing.
            self.setText("Удерживайте Ctrl / Alt / Shift / Win")
            self.setPlaceholderText("Затем нажмите основную клавишу")
            event.accept()
            return
        token = self._token_from_vk(vk)
        self._hotkey_value = "+".join(parts + [token])
        self.setText(self._format_value(self._hotkey_value))
        self._armed = False
        self.setPlaceholderText("Нажмите, чтобы переназначить")
        event.accept()

    def value(self):
        return self._hotkey_value


class GarlandWidget(QWidget):
    """Subtle festive garland used as a thin decorative header separator."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(42)
        self.setAttribute(Qt.WA_TranslucentBackground)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        p.setPen(QPen(QColor(119, 102, 132, 150), 1.2))
        path = QPainterPath()
        path.moveTo(0, 4)
        path.cubicTo(w*0.25, 30, w*0.70, 30, w, 4)
        p.drawPath(path)
        colors = [QColor("#F47B20"), QColor("#62A7E8"), QColor("#D85D78"), QColor("#65B982"), QColor("#E8C36A")]
        count = max(8, w // 42)
        for i in range(count):
            x = int((i + 0.5) * w / count)
            t = x / max(1, w)
            y = int(4 + 26 * (4*t*(1-t)))
            color = colors[i % len(colors)]
            glow = QRadialGradient(x, y+7, 11)
            glow.setColorAt(0, QColor(color.red(), color.green(), color.blue(), 65))
            glow.setColorAt(1, QColor(color.red(), color.green(), color.blue(), 0))
            p.setPen(Qt.NoPen); p.setBrush(glow); p.drawEllipse(x-11, y-4, 22, 22)
            p.setBrush(color); p.drawRoundedRect(x-2.7, y, 5.4, 11, 2, 2)
            p.setBrush(QColor(255,255,255,125)); p.drawEllipse(x-1.2, y+1, 2, 2)
        p.end()


class Dashboard(AnimatedDialog):
    configChanged = Signal(dict)

    def __init__(self, config, parent=None):
        super().__init__(parent)
        self.config = json.loads(json.dumps(config))
        self.setWindowTitle("ATLAS · Панель управления")
        self.setMinimumSize(980, 680)
        self.resize(1120, 760)

        shell = QHBoxLayout(self)
        shell.setContentsMargins(0, 0, 0, 0)
        shell.setSpacing(0)

        # Left navigation rail.
        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(218)
        side = QVBoxLayout(sidebar)
        side.setContentsMargins(17, 22, 17, 18)
        side.setSpacing(9)
        brand = QLabel("◈  ATLAS")
        brand.setObjectName("brand")
        side.addWidget(brand)
        subbrand = QLabel("DESKTOP WORKSPACE")
        subbrand.setObjectName("eyebrow")
        side.addWidget(subbrand)
        side.addSpacing(25)
        nav_caption = QLabel("РАЗДЕЛЫ")
        nav_caption.setObjectName("eyebrow")
        side.addWidget(nav_caption)

        self.nav_buttons = []
        self.pages = QStackedWidget()
        self.pages.setObjectName("contentStack")

        # Main overview page.
        general = QWidget()
        gl = QVBoxLayout(general)
        gl.setContentsMargins(2, 8, 2, 8)
        gl.setSpacing(15)
        intro = QFrame(); intro.setObjectName("heroCard")
        il = QVBoxLayout(intro); il.setContentsMargins(22, 20, 22, 20); il.setSpacing(6)
        hero_kicker = QLabel("РАБОЧЕЕ ПРОСТРАНСТВО")
        hero_kicker.setObjectName("eyebrow")
        hero_title = QLabel("Всё необходимое — под рукой")
        hero_title.setObjectName("heroTitle")
        hero_desc = QLabel("Управляйте быстрым доступом, внешним видом ATLAS и файлами в одном месте.")
        hero_desc.setObjectName("muted"); hero_desc.setWordWrap(True)
        il.addWidget(hero_kicker); il.addWidget(hero_title); il.addWidget(hero_desc)
        gl.addWidget(intro)

        # Hotkey card.
        hotkey_card = QFrame(); hotkey_card.setObjectName("surfaceCard")
        hc = QVBoxLayout(hotkey_card); hc.setContentsMargins(20, 18, 20, 18); hc.setSpacing(11)
        section_title = QLabel("Горячая клавиша")
        section_title.setObjectName("sectionTitle")
        section_desc = QLabel("Комбинация для вызова кругового меню ATLAS.")
        section_desc.setObjectName("muted")
        self.hotkey = HotkeyCapture(self.config.get("hotkey", "ctrl+space"))
        self.hotkey.setObjectName("hotkeyInput")
        hc.addWidget(section_title); hc.addWidget(section_desc); hc.addWidget(self.hotkey)
        hotkey_hint = QLabel("Нажмите на поле — старый бинд очистится. Удерживайте Ctrl, Alt, Shift или Win и нажмите новую клавишу.")
        hotkey_hint.setObjectName("hint"); hotkey_hint.setWordWrap(True)
        hc.addWidget(hotkey_hint)
        gl.addWidget(hotkey_card)

        # Appearance card.
        theme_card = QFrame(); theme_card.setObjectName("surfaceCard")
        tc = QVBoxLayout(theme_card); tc.setContentsMargins(20, 18, 20, 18); tc.setSpacing(10)
        theme_title = QLabel("Внешний вид"); theme_title.setObjectName("sectionTitle")
        theme_desc = QLabel("Основной цвет акцента интерфейса и кругового меню."); theme_desc.setObjectName("muted")
        self.accent_btn = QPushButton("Выбрать цвет акцента  →")
        self.accent_btn.setObjectName("secondary")
        self.accent_btn.clicked.connect(self.pick_accent)
        self.accent_preview = QLabel(self.config.get("accent", "#F47B20")); self.accent_preview.setObjectName("pill")
        color_row = QHBoxLayout(); color_row.addWidget(self.accent_btn); color_row.addWidget(self.accent_preview); color_row.addStretch()
        tc.addWidget(theme_title); tc.addWidget(theme_desc); tc.addLayout(color_row)
        gl.addWidget(theme_card)
        reset_btn = QPushButton("Сбросить настройки")
        reset_btn.setObjectName("textButton"); reset_btn.clicked.connect(self.reset_all)
        gl.addWidget(reset_btn, 0, Qt.AlignLeft)
        gl.addStretch()

        # Radial menu editor page.
        menu_page = QWidget(); ml = QVBoxLayout(menu_page); ml.setContentsMargins(2, 8, 2, 8); ml.setSpacing(12)
        menu_card = QFrame(); menu_card.setObjectName("surfaceCard")
        mc = QVBoxLayout(menu_card); mc.setContentsMargins(20, 18, 20, 18); mc.setSpacing(10)
        menu_title = QLabel("Элементы кругового меню"); menu_title.setObjectName("sectionTitle")
        menu_desc = QLabel("Меняйте порядок разделов, включайте и отключайте их."); menu_desc.setObjectName("muted")
        self.items_list = QListWidget(); self.items_list.setObjectName("itemList")
        self.items_list.setDragDropMode(QListWidget.InternalMove)
        mc.addWidget(menu_title); mc.addWidget(menu_desc); mc.addWidget(self.items_list, 1)
        self.populate_items()
        add_row = QHBoxLayout()
        self.new_name = QLineEdit(); self.new_name.setPlaceholderText("Название нового раздела")
        self.new_kind = QComboBox()
        self.new_kind.addItem("Конвертации", "converter")
        self.new_kind.addItem("Хранилище", "storage")
        self.new_kind.addItem("Дашборд", "dashboard")
        add = QPushButton("＋ Добавить"); add.setObjectName("secondary"); add.clicked.connect(self.add_item)
        remove = QPushButton("Удалить выбранное"); remove.setObjectName("textButton"); remove.clicked.connect(self.remove_item)
        add_row.addWidget(self.new_name, 1); add_row.addWidget(self.new_kind); add_row.addWidget(add)
        mc.addLayout(add_row); mc.addWidget(remove, 0, Qt.AlignLeft)
        ml.addWidget(menu_card, 1)

        # Storage page.
        storage_page = QWidget(); sl = QVBoxLayout(storage_page); sl.setContentsMargins(2, 8, 2, 8); sl.setSpacing(12)
        storage_card = QFrame(); storage_card.setObjectName("surfaceCard")
        sc = QVBoxLayout(storage_card); sc.setContentsMargins(20, 18, 20, 18); sc.setSpacing(12)
        storage_title = QLabel("Хранилище ATLAS"); storage_title.setObjectName("sectionTitle")
        storage_desc = QLabel("Файлы, добавленные в ATLAS, копируются в отдельную папку. Исходники остаются на месте.")
        storage_desc.setObjectName("muted"); storage_desc.setWordWrap(True)
        path_label = QLabel(str(STORAGE_DIR)); path_label.setObjectName("pathBox")
        path_label.setTextInteractionFlags(Qt.TextSelectableByMouse); path_label.setWordWrap(True)
        open_btn = QPushButton("Открыть папку  →"); open_btn.setObjectName("secondary")
        open_btn.clicked.connect(lambda: os.startfile(str(STORAGE_DIR)))
        sc.addWidget(storage_title); sc.addWidget(storage_desc); sc.addWidget(path_label); sc.addWidget(open_btn, 0, Qt.AlignLeft)
        sl.addWidget(storage_card); sl.addStretch()

        pages = [("Обзор", "⌂", general), ("Круговое меню", "◉", menu_page), ("Хранилище", "▤", storage_page)]
        for index, (label, icon, page) in enumerate(pages):
            button = QPushButton(f"{icon}    {label}")
            button.setObjectName("navButton")
            button.setCheckable(True)
            button.clicked.connect(lambda checked=False, i=index: self.select_page(i))
            side.addWidget(button)
            self.nav_buttons.append(button)
            self.pages.addWidget(page)
        side.addStretch()
        side_status = QLabel("●  ATLAS АКТИВЕН")
        side_status.setObjectName("sidebarStatus")
        side.addWidget(side_status)
        side_version = QLabel("DESKTOP · WINDOWS")
        side_version.setObjectName("eyebrow")
        side.addWidget(side_version)
        shell.addWidget(sidebar)

        # Main content area with decorative garland and compact status row.
        content = QWidget(); content.setObjectName("mainContent")
        cr = QVBoxLayout(content); cr.setContentsMargins(24, 0, 24, 20); cr.setSpacing(14)
        garland = GarlandWidget(); cr.addWidget(garland)
        top = QHBoxLayout()
        breadcrumb = QLabel("ATLAS  /  ПАНЕЛЬ УПРАВЛЕНИЯ")
        breadcrumb.setObjectName("eyebrow")
        top.addWidget(breadcrumb); top.addStretch()
        self.clock_label = QLabel(datetime.now().strftime("%d.%m.%Y  ·  %H:%M"))
        self.clock_label.setObjectName("muted")
        top.addWidget(self.clock_label)
        status = QLabel("●  СИСТЕМА АКТИВНА")
        status.setObjectName("statusPill")
        top.addWidget(status)
        cr.addLayout(top)
        cr.addWidget(self.pages, 1)

        footer = QHBoxLayout()
        footer_note = QLabel("Изменения вступят в силу после сохранения.")
        footer_note.setObjectName("muted")
        footer.addWidget(footer_note); footer.addStretch()
        save = QPushButton("Сохранить изменения  →")
        save.setObjectName("primary")
        save.clicked.connect(self.save)
        footer.addWidget(save)
        cr.addLayout(footer)
        shell.addWidget(content, 1)
        self.select_page(0)

    def select_page(self, index):
        self.pages.setCurrentIndex(index)
        for i, button in enumerate(self.nav_buttons):
            button.setChecked(i == index)

    def reset_all(self):
        answer = QMessageBox.question(
            self, "Сброс ATLAS",
            "Вернуть все параметры приложения к исходным?\nБудут сброшены тема, горячая клавиша и состав кругового меню.",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No
        )
        if answer != QMessageBox.Yes:
            return
        self.config = json.loads(json.dumps(DEFAULT_CONFIG))
        save_config(self.config)
        self.configChanged.emit(self.config)
        QMessageBox.information(self, "ATLAS", "Настройки восстановлены.")
        self.close()

    def pick_accent(self):
        color = QColorDialog.getColor(QColor(self.config.get("accent", "#F47B20")), self, "Цвет акцента")
        if color.isValid():
            self.config["accent"] = color.name()
            self.accent_preview.setText(color.name())
            self.accent_preview.setStyleSheet(f"color:{color.name()};")

    def populate_items(self):
        self.items_list.clear()
        for item in self.config.get("items", []):
            label = f"{item.get('icon','•')}   {item.get('name','Раздел')}    ·    {item.get('kind','custom')}"
            li = QListWidgetItem(label)
            li.setData(Qt.UserRole, item)
            li.setFlags(li.flags() | Qt.ItemIsUserCheckable | Qt.ItemIsDragEnabled | Qt.ItemIsDropEnabled)
            li.setCheckState(Qt.Checked if item.get("enabled", True) else Qt.Unchecked)
            self.items_list.addItem(li)

    def add_item(self):
        name = self.new_name.text().strip()
        if not name: return
        kind = self.new_kind.currentData()
        icon = {"converter":"⇄", "storage":"▤", "dashboard":"⚙"}.get(kind, "•")
        item = {"name": name, "kind": kind, "icon": icon, "enabled": True}
        li = QListWidgetItem(f"{icon}   {name}    ·    {kind}")
        li.setData(Qt.UserRole, item)
        li.setFlags(li.flags() | Qt.ItemIsUserCheckable | Qt.ItemIsDragEnabled | Qt.ItemIsDropEnabled)
        li.setCheckState(Qt.Checked)
        self.items_list.addItem(li)
        self.new_name.clear()

    def remove_item(self):
        row = self.items_list.currentRow()
        if row >= 0: self.items_list.takeItem(row)

    def save(self):
        hotkey_value = self.hotkey.value().strip()
        if not hotkey_value:
            QMessageBox.warning(self, "Горячая клавиша не назначена", "Назначьте новую комбинацию перед сохранением. Нажмите на поле и затем клавишу.")
            return
        self.config["hotkey"] = hotkey_value
        items = []
        for i in range(self.items_list.count()):
            li = self.items_list.item(i)
            item = li.data(Qt.UserRole).copy()
            item["enabled"] = li.checkState() == Qt.Checked
            items.append(item)
        self.config["items"] = items
        save_config(self.config)
        self.configChanged.emit(self.config)
        self.close()


class HotkeyBridge(QObject):
    activated = Signal()

class WindowsHotkeyFilter(QAbstractNativeEventFilter):
    WM_HOTKEY = 0x0312
    def __init__(self, callback):
        super().__init__()
        self.callback = callback
    def nativeEventFilter(self, event_type, message):
        try:
            msg = ctypes.cast(int(message), ctypes.POINTER(wintypes.MSG)).contents
            if msg.message == self.WM_HOTKEY and msg.wParam == 1:
                self.callback()
                return True, 0
        except Exception as exc:
            log_error("Native hotkey filter: " + repr(exc))
        return False, 0

class AtlasApp(QObject):
    MOD_ALT, MOD_CONTROL, MOD_SHIFT, MOD_WIN, MOD_NOREPEAT = 1, 2, 4, 8, 0x4000
    def __init__(self, app):
        super().__init__()
        self.app = app
        self.config = load_config()
        self.radial = RadialMenu(self.config)
        self.radial.selected.connect(self.open_section)
        self.converter = None
        self.storage = None
        self.dashboard = None
        self.active_dialog = None
        self.bridge = HotkeyBridge()
        self.bridge.activated.connect(self.toggle_radial)
        self.hotkey_filter = WindowsHotkeyFilter(self.bridge.activated.emit)
        self.app.installNativeEventFilter(self.hotkey_filter)

        self.tray = QSystemTrayIcon(make_icon(self.config.get("accent", "#F47B20")), app)
        menu = QMenu()
        open_action = QAction("Открыть", menu)
        open_action.triggered.connect(self.open_dashboard)
        exit_action = QAction("Exit", menu)
        exit_action.triggered.connect(self.exit_app)
        menu.addAction(open_action)
        menu.addSeparator()
        menu.addAction(exit_action)
        self.tray.setContextMenu(menu)
        self.tray.activated.connect(self.tray_activated)
        self.tray.setToolTip("ATLAS · " + HotkeyCapture._format_value(self.config.get("hotkey", "ctrl+space")))

        if QSystemTrayIcon.isSystemTrayAvailable():
            self.tray.show()
            QTimer.singleShot(1000, lambda: self.tray.showMessage(
                "ATLAS запущен", "Приложение работает в системном трее.",
                QSystemTrayIcon.Information, 2500))
        else:
            log_error("System tray is unavailable; opening dashboard as fallback.")
            QTimer.singleShot(300, self.open_dashboard)
        self.register_hotkey()

    def parse_hotkey(self, value):
        parts = [p.strip().lower() for p in value.split("+") if p.strip()]
        mods = self.MOD_NOREPEAT
        key = None
        aliases = {"ctrl": self.MOD_CONTROL, "control": self.MOD_CONTROL,
                   "alt": self.MOD_ALT, "shift": self.MOD_SHIFT,
                   "win": self.MOD_WIN, "windows": self.MOD_WIN}
        keymap = {"space": 0x20, "tab": 0x09, "enter": 0x0D,
                  "esc": 0x1B, "escape": 0x1B, "insert": 0x2D,
                  "delete": 0x2E, "home": 0x24, "end": 0x23,
                  "backspace": 0x08, "pageup": 0x21, "pagedown": 0x22,
                  "left": 0x25, "up": 0x26, "right": 0x27, "down": 0x28,
                  "printscreen": 0x2C, "pause": 0x13, "capslock": 0x14,
                  "numlock": 0x90, "scrolllock": 0x91,
                  "numpad*": 0x6A, "numpad+": 0x6B, "numpadminus": 0x6D,
                  "numpaddecimal": 0x6E, "numpaddivide": 0x6F,
                  "numpadmultiply": 0x6A, "numpadplus": 0x6B,
                  "semicolon":0xBA, "equal":0xBB, "comma":0xBC, "minus":0xBD,
                  "period":0xBE, "slash":0xBF, "grave":0xC0, "leftbracket":0xDB,
                  "backslash":0xDC, "rightbracket":0xDD, "apostrophe":0xDE}
        for part in parts:
            if part in aliases:
                mods |= aliases[part]
            else:
                if key is not None:
                    raise ValueError("Укажите одну основную клавишу.")
                if part.startswith("vk_") and len(part) == 5:
                    # Backward compatibility: old versions persisted vk_XX values.
                    try:
                        key = int(part[3:], 16)
                    except ValueError:
                        key = None
                elif len(part) == 1 and part.isascii() and part.isalnum():
                    key = ord(part.upper())
                elif len(part) == 1 and part in "йцукенгшщзхъфывапролджэячсмитьбюё":
                    # Compatibility for hotkeys saved by older builds that stored
                    # the typed Cyrillic character instead of the physical key.
                    ru = "йцукенгшщзхъфывапролджэячсмитьбюё"
                    en = "qwertyuiop[]asdfghjkl;'zxcvbnm,./`"
                    key = ord(en[ru.index(part)].upper())
                elif part.startswith("f") and part[1:].isdigit() and 1 <= int(part[1:]) <= 24:
                    key = 0x70 + int(part[1:]) - 1
                elif part.startswith("numpad") and part[6:].isdigit() and len(part[6:]) == 1:
                    key = 0x60 + int(part[6:])
                elif part.startswith("key") and len(part) == 5:
                    try:
                        key = int(part[3:], 16)
                    except ValueError:
                        key = None
                else:
                    key = keymap.get(part)
                if key is None:
                    raise ValueError(f"Неизвестная клавиша: {part}")
        if key is None or mods == self.MOD_NOREPEAT:
            raise ValueError("Для глобальной горячей клавиши нужен модификатор: Ctrl, Alt, Shift или Win. Например: Ctrl+G.")
        return mods, key

    def register_hotkey(self):
        try:
            ctypes.windll.user32.UnregisterHotKey(None, 1)
        except Exception:
            pass
        value = self.config.get("hotkey", "ctrl+space")
        try:
            mods, key = self.parse_hotkey(value)
            if not ctypes.windll.user32.RegisterHotKey(None, 1, mods, key):
                raise OSError("Windows не зарегистрировала комбинацию: она может быть занята.")
            self.tray.setToolTip("ATLAS · " + HotkeyCapture._format_value(value))
            log_error(f"Hotkey registered: {value}")
        except Exception as exc:
            log_error(f"Hotkey registration failed for {value}: {exc!r}")
            QTimer.singleShot(500, lambda msg=str(exc), val=value: QMessageBox.warning(
                None, "Горячая клавиша ATLAS",
                f"Не удалось зарегистрировать «{HotkeyCapture._format_value(val)}».\n{msg}\n\n"
                "Откройте настройки и попробуйте Ctrl+Shift+Space."))

    def _visible_dialog(self):
        for dialog in (self.dashboard, self.converter, self.storage):
            if dialog is not None and dialog.isVisible():
                return dialog
        return None

    def toggle_radial(self):
        if self.radial.isVisible():
            self.radial.fade_close()
            return
        dialog = self._visible_dialog()
        if dialog is not None:
            # A hotkey press switches modes: close the current window first,
            # then reveal the radial menu after its fade-out completes.
            dialog.close()
            QTimer.singleShot(190, self.radial.show_at_cursor)
            return
        self.radial.show_at_cursor()

    def tray_activated(self, reason):
        if reason == QSystemTrayIcon.DoubleClick:
            self.open_dashboard()

    def _show_dialog(self, dialog):
        if self.radial.isVisible():
            self.radial.fade_close()
        self.active_dialog = dialog
        dialog.show()
        dialog.raise_()
        dialog.activateWindow()

    def open_section(self, kind):
        if kind == "converter":
            if self.converter is None:
                self.converter = ConverterDialog()
            self._show_dialog(self.converter)
        elif kind == "storage":
            if self.storage is None:
                self.storage = StorageDialog()
            self.storage.refresh()
            self._show_dialog(self.storage)
        elif kind == "dashboard":
            self.open_dashboard()

    def open_dashboard(self):
        if self.dashboard is not None and self.dashboard.isVisible():
            self.dashboard.raise_()
            self.dashboard.activateWindow()
            return
        self.dashboard = Dashboard(self.config)
        self.dashboard.configChanged.connect(self.apply_config)
        self._show_dialog(self.dashboard)

    def apply_config(self, config):
        self.config = config
        self.radial.config = config
        self.radial.update()
        self.tray.setIcon(make_icon(config.get("accent", "#F47B20")))
        self.register_hotkey()

    def exit_app(self):
        try:
            ctypes.windll.user32.UnregisterHotKey(None, 1)
        except Exception:
            pass
        self.tray.hide()
        self.app.quit()

def apply_style(app):
    app.setStyleSheet("""
    QWidget { color: #EEEAF3; font-family: 'Segoe UI'; font-size: 10pt; }
    QDialog, QMainWindow { background: #09080D; }
    QWidget#mainContent { background: #09080D; }
    QFrame#sidebar { background: #100D16; border-right: 1px solid #2B2235; }
    QLabel#heading { font-size: 24pt; font-weight: 700; color: #F5F1F8; }
    QLabel#brand { font-size: 23pt; font-weight: 900; letter-spacing: 2px; color: #F47B20; }
    QLabel#eyebrow { color: #81778D; font-size: 8pt; font-weight: 700; letter-spacing: 1.6px; }
    QLabel#heroTitle { color: #F7F1FA; font-size: 16pt; font-weight: 700; }
    QLabel#sectionTitle { color: #F2ECF6; font-size: 12pt; font-weight: 700; }
    QLabel#muted { color: #9B92A5; }
    QLabel#hint { color: #A99FB2; font-size: 9pt; }
    QLabel#statusPill { color: #F6A15D; background: #24160F; border: 1px solid #59341F; border-radius: 12px; padding: 7px 11px; font-size: 8pt; font-weight: 700; }
    QLabel#sidebarStatus { color: #D89A65; background: #211710; border: 1px solid #4B3022; border-radius: 9px; padding: 9px 10px; font-size: 8pt; font-weight: 700; }
    QLabel#dropSymbol { color: #F47B20; font-size: 29pt; font-weight: 300; }
    QLabel#dropTitle { font-size: 12pt; font-weight: 600; }
    QLabel#pill { background: #25170F; border: 1px solid #704323; border-radius: 10px; padding: 8px 12px; color: #FF9B50; font-weight: 700; }
    QLabel#pathBox { background: #0D0B12; border: 1px solid #33283D; border-radius: 9px; padding: 12px; color: #BDB3C8; }
    QFrame#heroCard { background: qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 #211622, stop:1 #141019); border: 1px solid #3B2A43; border-left: 3px solid #F47B20; border-radius: 14px; }
    QFrame#surfaceCard { background: qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 #15111B, stop:1 #100E15); border: 1px solid #302638; border-radius: 13px; }
    QFrame#dropFrame { background: #111019; border: 1px dashed #69452D; border-radius: 16px; }
    QFrame#dropFrame[active="true"] { background: #26180F; border: 1px solid #F47B20; }
    QPushButton { background: #1A1621; border: 1px solid #3A3044; border-radius: 9px; padding: 10px 15px; color: #E7E0ED; }
    QPushButton:hover { background: #282031; border-color: #8A5938; }
    QPushButton#primary { background: #D96B1D; border: 1px solid #F18A3C; color: #FFFFFF; font-weight: 800; padding: 12px 19px; }
    QPushButton#primary:hover { background: #F17B26; }
    QPushButton#secondary { background: #26180F; border: 1px solid #684027; color: #FF9A4C; font-weight: 700; }
    QPushButton#secondary:hover { background: #352116; border-color: #F47B20; }
    QPushButton#subtle, QPushButton#textButton { background: transparent; border: 1px solid transparent; color: #A69BAF; }
    QPushButton#subtle:hover, QPushButton#textButton:hover { color: #FF9A4C; background: #211710; }
    QPushButton#navButton { text-align: left; background: transparent; border: 1px solid transparent; color: #B8AFBF; padding: 12px 13px; font-weight: 600; }
    QPushButton#navButton:hover { background: #1B1521; border-color: #382B42; color: #F4ECF8; }
    QPushButton#navButton:checked { background: #2A1B16; border: 1px solid #5C3825; border-left: 3px solid #F47B20; color: #FFB16E; }
    QLineEdit, QComboBox, QSpinBox { background: #0D0B12; border: 1px solid #3A3044; border-radius: 9px; padding: 10px 12px; selection-background-color: #A94E12; }
    QLineEdit:focus, QComboBox:focus, QSpinBox:focus { border: 1px solid #E97925; background: #171019; }
    QLineEdit#hotkeyInput { background: #0D0B12; border: 1px solid #704323; color: #FF9A4C; font-size: 13pt; font-weight: 800; padding: 14px; selection-background-color: #A94E12; }
    QLineEdit#hotkeyInput:focus { border: 1px solid #F47B20; background: #1A120F; }
    QComboBox QAbstractItemView { background: #17121D; selection-background-color: #60391F; }
    QListWidget { background: #0D0B12; border: 1px solid #33283D; border-radius: 10px; padding: 8px; }
    QListWidget::item { background: #191420; border: 1px solid #302638; border-radius: 8px; padding: 10px; margin: 3px; }
    QListWidget::item:selected { border: 1px solid #A85B2A; background: #281A14; }
    QProgressBar { background: #100D16; border: 1px solid #3A3044; border-radius: 6px; height: 8px; }
    QProgressBar::chunk { background: #F47B20; border-radius: 6px; }
    QMenu { background: #17121D; border: 1px solid #3A3044; padding: 6px; }
    QMenu::item { padding: 8px 25px; border-radius: 5px; }
    QMenu::item:selected { background: #302013; color: #FF9A4C; }
    QMessageBox { background: #111019; }
    QScrollBar:vertical { background: #0D0B12; width: 10px; margin: 2px; }
    QScrollBar::handle:vertical { background: #45394F; border-radius: 4px; min-height: 24px; }
    QScrollBar::handle:vertical:hover { background: #8A5129; }
    """)


def main():
    try:
        if sys.platform != "win32":
            raise RuntimeError("ATLAS рассчитан на Windows 10/11.")
        app = QApplication(sys.argv)
        app.setApplicationName(APP_NAME)
        app.setQuitOnLastWindowClosed(False)
        apply_style(app)
        app.setWindowIcon(make_icon())
        log_error("ATLAS startup")
        log_error(f"System tray available: {QSystemTrayIcon.isSystemTrayAvailable()}")
        atlas = AtlasApp(app)
        sys.exit(app.exec())
    except Exception:
        details = traceback.format_exc()
        log_error(details)
        try:
            app = QApplication.instance() or QApplication(sys.argv)
            QMessageBox.critical(None, "ATLAS — ошибка запуска",
                "Не удалось запустить ATLAS. Лог: " + str(LOG_PATH) + "\\n\\n" + details[-2500:])
        except Exception:
            print(details)
        raise

if __name__ == "__main__":
    main()
