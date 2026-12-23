import sys
import os
import re
import io
import csv
import html
import json
import shutil
import zipfile
import tempfile
import subprocess
import ctypes
import traceback
from ctypes import wintypes
from pathlib import Path
from datetime import datetime
import urllib.request
import urllib.error
import random
import uuid
import webbrowser
import time

from PySide6.QtCore import (
    Qt, QPoint, QRect, QTimer, Signal, QObject, QSize, Property, QThread, QDateTime,
    QPropertyAnimation, QEasingCurve, QAbstractNativeEventFilter, QVariantAnimation
)

from PySide6.QtGui import (
    QColor, QPainter, QPen, QFont, QIcon, QAction, QCursor, QImage,
    QLinearGradient, QRadialGradient, QPainterPath, QFontDatabase
)

from PySide6.QtWidgets import (
    QApplication, QWidget, QDialog, QSystemTrayIcon, QMenu,
    QVBoxLayout, QHBoxLayout, QGridLayout, QLabel, QPushButton, QFrame,
    QStackedWidget, QLineEdit, QComboBox, QListWidget, QListWidgetItem,
    QFileDialog, QMessageBox, QSpinBox, QScrollArea, QProgressBar,
    QTextEdit, QDateTimeEdit,
    QGraphicsOpacityEffect, QSizePolicy
)

APP_NAME = "ATLAS"
__version__ = "2.0.0"
APP_ROOT = Path(__file__).resolve().parent
GITHUB_REPO = "neirov/ATLAS"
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


DEFAULT_THEME = {
    "accent": "#F47B20",
    "background": "#0B0C10",
    "surface": "#13151B",
    "surface_alt": "#191C24",
    "sidebar": "#0F1116",
    "border": "#262A36",
    "text": "#F1F3F7",
    "text_muted": "#9BA3B4",
    "text_dim": "#6E7687",
    "button_text": "auto",
    "font_family": "Segoe UI",
    "font_size": 10,
    "radius": 14,
    "sidebar_width": 228,
    "card_height": 136,
    "ui_scale": 100,
}

THEME_PRESETS = [
    {
        "id": "ember",
        "name": "Янтарная",
        "subtitle": "Тёплый графит",
        "theme": {
            "accent": "#F47B20",
            "background": "#0B0C10",
            "surface": "#13151B",
            "surface_alt": "#191C24",
            "sidebar": "#0F1116",
            "border": "#262A36",
            "text": "#F1F3F7",
            "text_muted": "#9BA3B4",
            "text_dim": "#6E7687",
            "button_text": "auto",
        },
    },
    {
        "id": "sapphire",
        "name": "Синяя",
        "subtitle": "Глубокий сапфир",
        "theme": {
            "accent": "#4F8CFF",
            "background": "#080D17",
            "surface": "#0F1726",
            "surface_alt": "#152033",
            "sidebar": "#0B111E",
            "border": "#22324D",
            "text": "#EDF3FF",
            "text_muted": "#93A8C8",
            "text_dim": "#667A99",
            "button_text": "auto",
        },
    },
    {
        "id": "arctic",
        "name": "Голубая",
        "subtitle": "Чистый лёд",
        "theme": {
            "accent": "#38BDF8",
            "background": "#071015",
            "surface": "#0D1A22",
            "surface_alt": "#13242E",
            "sidebar": "#0A141B",
            "border": "#1F3745",
            "text": "#EAF7FD",
            "text_muted": "#8CB3C4",
            "text_dim": "#5E8293",
            "button_text": "auto",
        },
    },
    {
        "id": "sakura",
        "name": "Розовая",
        "subtitle": "Мягкая сакура",
        "theme": {
            "accent": "#F472B6",
            "background": "#100B11",
            "surface": "#19121B",
            "surface_alt": "#221825",
            "sidebar": "#140E16",
            "border": "#36253B",
            "text": "#FAF0F6",
            "text_muted": "#B899AD",
            "text_dim": "#876A7D",
            "button_text": "auto",
        },
    },
    {
        "id": "emerald",
        "name": "Изумруд",
        "subtitle": "Свежая мята",
        "theme": {
            "accent": "#34D399",
            "background": "#08100E",
            "surface": "#0F1A17",
            "surface_alt": "#152420",
            "sidebar": "#0B1412",
            "border": "#223A33",
            "text": "#ECFBF5",
            "text_muted": "#8FB3A5",
            "text_dim": "#628276",
            "button_text": "auto",
        },
    },
    {
        "id": "violet",
        "name": "Лаванда",
        "subtitle": "Вечерний неон",
        "theme": {
            "accent": "#A78BFA",
            "background": "#0C0A14",
            "surface": "#151221",
            "surface_alt": "#1D192D",
            "sidebar": "#100D1B",
            "border": "#2F2947",
            "text": "#F2EFFB",
            "text_muted": "#A399C2",
            "text_dim": "#756C91",
            "button_text": "auto",
        },
    },
    {
        "id": "obsidian",
        "name": "Золото",
        "subtitle": "OLED-графит",
        "theme": {
            "accent": "#E5B85C",
            "background": "#050506",
            "surface": "#0E0E10",
            "surface_alt": "#151518",
            "sidebar": "#09090B",
            "border": "#26262B",
            "text": "#F5F3EE",
            "text_muted": "#A39E93",
            "text_dim": "#736F66",
            "button_text": "auto",
        },
    },
    {
        "id": "daylight",
        "name": "Светлая",
        "subtitle": "Дневной минимализм",
        "theme": {
            "accent": "#2563EB",
            "background": "#F3F5F9",
            "surface": "#FFFFFF",
            "surface_alt": "#EEF2F7",
            "sidebar": "#EAEEF5",
            "border": "#D5DCE6",
            "text": "#111827",
            "text_muted": "#526074",
            "text_dim": "#7A8799",
            "button_text": "auto",
        },
    },
]

COLOR_FIELDS = [
    ("accent", "Акцент"),
    ("background", "Панель"),
    ("surface", "Поверхность"),
    ("surface_alt", "Поверхность (светлая)"),
    ("sidebar", "Боковая панель"),
    ("border", "Границы"),
    ("text", "Основной текст"),
    ("text_muted", "Второстепенный текст"),
    ("text_dim", "Подписи и метки"),
    ("button_text", "Текст на кнопках"),
]

PRESET_COLORS = [
    "#F47B20", "#FF9A4C", "#E8C36A", "#F2D06B", "#D85D78", "#E0555F",
    "#62A7E8", "#4C8FE0", "#65B982", "#8FC9A4", "#A78BFA", "#7C5CE0",
    "#FFFFFF", "#E9E4F0", "#948BA0", "#5A5168", "#2A2236", "#141019",
    "#07060B", "#000000", "#1B1424", "#100D18", "#3B2A1F", "#A96B3A",
]

DEFAULT_CONFIG = {
    "hotkey": "ctrl+space",
    "theme": dict(DEFAULT_THEME),
    "telegram": {"api": "", "chat_id": None, "username": None},
    "items": [
        {"name": "Конвертации", "kind": "converter", "icon": "⇄", "enabled": True},
        {"name": "Заметки", "kind": "notes", "icon": "✎", "enabled": True},
        {"name": "Хранилище", "kind": "storage", "icon": "▤", "enabled": True},
        {"name": "Настройки", "kind": "dashboard", "icon": "⚙", "enabled": True}
    ]
}



def normalize_theme(theme):
    """Return a complete theme dict, filling any missing key from the defaults."""
    result = dict(DEFAULT_THEME)
    if isinstance(theme, dict):
        for key in DEFAULT_THEME:
            value = theme.get(key)
            if value is not None and value != "":
                result[key] = value
    return result


def theme_of(config):
    return normalize_theme((config or {}).get("theme"))


def load_config():
    try:
        data = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
        merged = json.loads(json.dumps(DEFAULT_CONFIG))
        for key, value in data.items():
            if key != "theme":
                merged[key] = value
        theme = dict(DEFAULT_THEME)
        raw = data.get("theme")
        if isinstance(raw, dict):
            for key in DEFAULT_THEME:
                if raw.get(key) not in (None, ""):
                    theme[key] = raw[key]
        else:
            if data.get("accent"):
                theme["accent"] = data["accent"]
            if data.get("background"):
                theme["background"] = data["background"]
        merged["theme"] = theme
        if not isinstance(merged.get("items"), list):
            merged["items"] = DEFAULT_CONFIG["items"]
        return merged
    except Exception:
        return json.loads(json.dumps(DEFAULT_CONFIG))


def save_config(config):
    CONFIG_PATH.write_text(json.dumps(config, ensure_ascii=False, indent=2), encoding="utf-8")


def human_size(size):
    value = float(size)
    for unit in ("Б", "КБ", "МБ", "ГБ", "ТБ"):
        if value < 1024 or unit == "ТБ":
            return f"{value:.1f} {unit}" if unit != "Б" else f"{int(value)} Б"
        value /= 1024
    return str(size)


def storage_stats():
    files = [p for p in STORAGE_DIR.iterdir() if p.is_file()]
    total = 0
    for p in files:
        try:
            total += p.stat().st_size
        except OSError:
            pass
    return len(files), total

# ---------------------------------------------------------------------------
# Auto-update via GitHub
# ---------------------------------------------------------------------------
UPDATE_EXCLUDE_DIRS = {".venv", "venv", "__pycache__", ".git", "storage", ".idea", ".vscode"}
UPDATE_EXCLUDE_FILES = {"config.json", "notes.json", "atlas.log"}


def _parse_version(text):
    numbers = re.findall(r"\d+", str(text or ""))
    return tuple(int(n) for n in numbers[:4]) or (0,)


def _github_json(path, timeout=8):
    request = urllib.request.Request(
        "https://api.github.com" + path,
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": f"ATLAS/{__version__}",
        })
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8"))


def check_for_update(config, timeout=8):
    """Return update info dict or None when already up to date."""
    try:
        release = _github_json(f"/repos/{GITHUB_REPO}/releases/latest", timeout)
        tag = release.get("tag_name") or ""
        if tag and _parse_version(tag) > _parse_version(__version__):
            return {
                "tag": tag,
                "version": tag.lstrip("vV"),
                "notes": (release.get("body") or "").strip(),
                "zip": f"https://github.com/{GITHUB_REPO}/archive/refs/tags/{tag}.zip",
                "page": release.get("html_url"),
            }
        return None
    except urllib.error.HTTPError as exc:
        if exc.code != 404:
            raise
    except Exception:
        pass

    # Релизов ещё нет — сравниваем последний коммит основной ветки.
    try:
        commits = _github_json(f"/repos/{GITHUB_REPO}/commits?per_page=1", timeout)
        if not commits:
            return None
        sha = commits[0]["sha"]
        if sha == (config.get("update_commit") or ""):
            return None
        return {
            "tag": sha[:7],
            "version": sha[:7],
            "notes": (commits[0]["commit"]["message"] or "").strip(),
            "zip": f"https://github.com/{GITHUB_REPO}/archive/{sha}.zip",
            "page": commits[0].get("html_url"),
            "commit": sha,
        }
    except Exception as exc:
        log_error("Update check failed: " + repr(exc))
        return None

def apply_update(info):
    """Download the tag archive and sync every file except user data."""
    marker = APP_ROOT / ".update_pending"
    marker.write_text("pending", encoding="utf-8")

    with tempfile.TemporaryDirectory() as tmp:
        archive = Path(tmp) / "update.zip"
        request = urllib.request.Request(
            info["zip"], headers={"User-Agent": f"ATLAS/{__version__}"})
        with urllib.request.urlopen(request, timeout=120) as response:
            with archive.open("wb") as handle:
                shutil.copyfileobj(response, handle)

        with zipfile.ZipFile(archive) as zf:
            zf.extractall(tmp)

        candidates = [p for p in Path(tmp).iterdir() if p.is_dir()]
        source = candidates[0] if candidates else Path(tmp)

        copied = 0
        for path in source.rglob("*"):
            if not path.is_file():
                continue
            relative = path.relative_to(source)
            if any(part in UPDATE_EXCLUDE_DIRS for part in relative.parts):
                continue
            if relative.name in UPDATE_EXCLUDE_FILES:
                continue
            target = APP_ROOT / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            if target.exists():
                shutil.copy2(target, target.with_name(target.name + ".bak"))
            shutil.copy2(path, target)
            copied += 1
    return copied


def restart_app():
    try:
        ctypes.windll.user32.UnregisterHotKey(None, 1)
    except Exception:
        pass
    try:
        environment = dict(os.environ)
        environment["ATLAS_WAIT_PID"] = str(os.getpid())
        subprocess.Popen([sys.executable, str(APP_ROOT / "app.py")],
                         cwd=str(APP_ROOT), env=environment, close_fds=True)
    except Exception as exc:
        log_error("Restart failed: " + repr(exc))
    QApplication.quit()


def cleanup_backups():
    """Remove .bak files left behind by a completed update."""
    marker = APP_ROOT / ".update_pending"
    if not marker.is_file():
        return 0
    removed = 0
    for path in APP_ROOT.rglob("*.bak"):
        try:
            relative = path.relative_to(APP_ROOT)
        except ValueError:
            continue
        if any(part in UPDATE_EXCLUDE_DIRS for part in relative.parts):
            continue
        try:
            path.unlink()
            removed += 1
        except OSError:
            pass
    try:
        marker.unlink()
    except OSError:
        pass
    return removed


def _pid_alive(pid):
    if sys.platform != "win32":
        return False
    PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
    STILL_ACTIVE = 259
    kernel32 = ctypes.windll.kernel32
    handle = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if not handle:
        return False
    try:
        code = ctypes.c_ulong()
        if kernel32.GetExitCodeProcess(handle, ctypes.byref(code)):
            return code.value == STILL_ACTIVE
        return False
    finally:
        kernel32.CloseHandle(handle)

# ---------------------------------------------------------------------------
# Notes + Telegram reminders
# ---------------------------------------------------------------------------
NOTES_PATH = APP_DIR / "notes.json"
ATLAS_BOT = "allcloudy_bot"
ATLAS_API_DEFAULT = "https://muddy-firefly-1234.artemneirov.workers.dev"
CURRENT_THEME = dict(DEFAULT_THEME)


def load_notes():
    try:
        data = json.loads(NOTES_PATH.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except Exception:
        return []


def save_notes(notes):
    NOTES_PATH.write_text(json.dumps(notes, ensure_ascii=False, indent=2), encoding="utf-8")


def atlas_api(config, path, payload=None, timeout=10):
    base = str((config.get("telegram") or {}).get("api", "")).strip() or ATLAS_API_DEFAULT
    url = base.rstrip("/") + path
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json",
        "User-Agent": "ATLAS/1.0 (Windows NT 10.0; Win64; x64)",
    }
    request = urllib.request.Request(
        url, data=data, method="POST" if data else "GET", headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", "replace").strip()[:300]
        raise RuntimeError(f"HTTP {exc.code}: {body or exc.reason}")


class ToggleSwitch(QWidget):
    """Pill switch used for per-note reminders."""

    toggled = Signal(bool)

    def __init__(self, checked=False, parent=None):
        super().__init__(parent)
        self.setFixedSize(46, 26)
        self.setCursor(Qt.PointingHandCursor)
        self._checked = bool(checked)
        self._knob = 1.0 if checked else 0.0
        self._anim = QPropertyAnimation(self, b"knob", self)
        self._anim.setDuration(160)
        self._anim.setEasingCurve(QEasingCurve.OutCubic)

    def get_knob(self):
        return self._knob

    def set_knob(self, value):
        self._knob = float(value)
        self.update()

    knob = Property(float, get_knob, set_knob)

    def isChecked(self):
        return self._checked

    def setChecked(self, value):
        value = bool(value)
        if value == self._checked:
            return
        self._checked = value
        self._anim.stop()
        self._anim.setStartValue(self._knob)
        self._anim.setEndValue(1.0 if value else 0.0)
        self._anim.start()

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.setChecked(not self._checked)
            self.toggled.emit(self._checked)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)

        accent = _safe_color(CURRENT_THEME.get("accent"))
        off = _safe_color(CURRENT_THEME.get("border"), "#2A2236")
        track = _mix(off, accent, self._knob)

        p.setPen(Qt.NoPen)
        p.setBrush(track)
        p.drawRoundedRect(self.rect().adjusted(0, 0, -1, -1), 13, 13)

        diameter = 20
        x = 3 + (self.width() - diameter - 6) * self._knob
        knob = QColor("#FFFFFF") if track.lightness() < 150 else QColor("#0B0910")
        p.setBrush(knob)
        p.setPen(QPen(QColor(0, 0, 0, 45), 1))
        p.drawEllipse(int(x), 3, diameter, diameter)
        p.end()

# ---------------------------------------------------------------------------
# Conversion engine
# ---------------------------------------------------------------------------
ARCHIVE_EXT = {".zip", ".7z"}
TEXT_EXT = {".txt", ".md", ".markdown", ".csv", ".tsv", ".json", ".xml",
            ".html", ".htm", ".log", ".ini", ".yaml", ".yml"}
IMAGE_EXT = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".gif", ".tif", ".tiff", ".ico"}
AUDIO_EXT = {".mp3", ".wav", ".ogg", ".flac", ".aac", ".m4a", ".opus", ".wma", ".aiff"}
VIDEO_EXT = {".mp4", ".mkv", ".avi", ".mov", ".webm", ".flv", ".wmv", ".m4v", ".mpg", ".mpeg"}

ARCHIVE_TARGETS = ["zip", "7z"]
TEXT_TARGETS = ["txt", "md", "json", "csv", "tsv", "html"]
IMAGE_TARGETS = ["png", "jpg", "webp", "bmp", "gif", "tiff", "ico"]
AUDIO_TARGETS = ["mp3", "wav", "ogg", "flac", "aac", "m4a"]
VIDEO_TARGETS = ["mp4", "mkv", "webm", "avi", "mov", "gif"]

IMAGE_ALIASES = {"jpeg": "jpg", "tif": "tiff"}
IMAGE_FORMATS = {"png": "PNG", "jpg": "JPG", "webp": "WEBP", "bmp": "BMP",
                 "gif": "GIF", "tiff": "TIFF", "ico": "ICO"}

AUDIO_CODECS = {
    "mp3": ["-vn", "-c:a", "libmp3lame", "-q:a", "2"],
    "wav": ["-vn", "-c:a", "pcm_s16le"],
    "ogg": ["-vn", "-c:a", "libvorbis", "-q:a", "5"],
    "flac": ["-vn", "-c:a", "flac"],
    "aac": ["-vn", "-c:a", "aac", "-b:a", "192k"],
    "m4a": ["-vn", "-c:a", "aac", "-b:a", "192k"],
}

VIDEO_CODECS = {
    "mp4": ["-map", "0:v:0", "-map", "0:a?", "-c:v", "libx264", "-preset", "medium",
            "-crf", "20", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart"],
    "mkv": ["-map", "0:v:0", "-map", "0:a?", "-c:v", "libx264", "-preset", "medium",
            "-crf", "20", "-c:a", "aac", "-b:a", "160k"],
    "webm": ["-map", "0:v:0", "-map", "0:a?", "-c:v", "libvpx-vp9", "-crf", "32",
             "-b:v", "0", "-c:a", "libopus"],
    "avi": ["-map", "0:v:0", "-map", "0:a?", "-c:v", "mpeg4", "-q:v", "4",
            "-c:a", "libmp3lame"],
    "mov": ["-map", "0:v:0", "-map", "0:a?", "-c:v", "libx264", "-preset", "medium",
            "-crf", "20", "-c:a", "aac"],
    "gif": ["-vf", "fps=12,scale=640:-1:flags=lanczos", "-an"],
}


def find_ffmpeg():
    """Look for ffmpeg on PATH and next to the application."""
    found = shutil.which("ffmpeg")
    if found:
        return found
    candidates = [APP_DIR / "ffmpeg.exe", Path(sys.executable).parent / "ffmpeg.exe"]
    try:
        candidates.append(Path(__file__).resolve().parent / "ffmpeg.exe")
    except NameError:
        pass
    for candidate in candidates:
        try:
            if candidate.is_file():
                return str(candidate)
        except OSError:
            continue
    return None


def conversion_targets(path):
    """Return the list of target extensions available for this file."""
    ext = path.suffix.lower()
    name = ext.lstrip(".")
    if ext in ARCHIVE_EXT:
        return [t for t in ARCHIVE_TARGETS if t != name]
    if ext in IMAGE_EXT:
        current = IMAGE_ALIASES.get(name, name)
        return [t for t in IMAGE_TARGETS if t != current]
    if ext in AUDIO_EXT:
        return [t for t in AUDIO_TARGETS if t != name]
    if ext in VIDEO_EXT:
        return [t for t in VIDEO_TARGETS if t != name] + list(AUDIO_TARGETS)
    if ext in TEXT_EXT:
        return [t for t in TEXT_TARGETS if t != name]
    return []


def _plain_from(data):
    if isinstance(data, str):
        return data
    if isinstance(data, list):
        lines = []
        for row in data:
            if isinstance(row, dict):
                lines.append("  ".join(f"{k}: {v}" for k, v in row.items()))
            else:
                lines.append(str(row))
        return "\n".join(lines)
    if isinstance(data, dict):
        return "\n".join(f"{k}: {v}" for k, v in data.items())
    return str(data)


def _rows_from(data):
    if isinstance(data, list):
        return [row if isinstance(row, dict) else {"value": row} for row in data]
    if isinstance(data, dict):
        return [data]
    return [{"value": data}]


def _convert_text(src, out, target):
    ext = src.suffix.lower()
    raw = src.read_text(encoding="utf-8-sig", errors="replace")
    data = raw
    if ext == ".json":
        data = json.loads(raw)
    elif ext in (".csv", ".tsv"):
        delimiter = "," if ext == ".csv" else "\t"
        data = list(csv.DictReader(io.StringIO(raw), delimiter=delimiter))
    elif ext in (".html", ".htm"):
        text = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", raw, flags=re.S | re.I)
        text = re.sub(r"<[^>]+>", " ", text)
        data = html.unescape(re.sub(r"[ \t]+", " ", text)).strip()

    if target == "json":
        out.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    elif target in ("csv", "tsv"):
        rows = _rows_from(data)
        fieldnames = []
        for row in rows:
            for key in row:
                if key not in fieldnames:
                    fieldnames.append(key)
        if not fieldnames:
            fieldnames = ["value"]
        delimiter = "," if target == "csv" else "\t"
        with out.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=fieldnames, delimiter=delimiter)
            writer.writeheader()
            for row in rows:
                writer.writerow({key: row.get(key, "") for key in fieldnames})
    elif target == "html":
        body = html.escape(_plain_from(data))
        out.write_text(
            "<!doctype html>\n<html><head><meta charset=\"utf-8\">"
            f"<title>{html.escape(src.stem)}</title></head>"
            f"<body><pre>{body}</pre></body></html>",
            encoding="utf-8")
    else:
        out.write_text(_plain_from(data), encoding="utf-8")


def _convert_image(src, out, target):
    image = QImage(str(src))
    if image.isNull():
        raise ValueError("Не удалось прочитать изображение.")
    fmt = IMAGE_FORMATS.get(target)
    if fmt is None:
        raise ValueError(f"Формат {target.upper()} не поддерживается.")
    if target == "ico" and (image.width() > 256 or image.height() > 256):
        image = image.scaled(256, 256, Qt.KeepAspectRatio, Qt.SmoothTransformation)
    if not image.save(str(out), fmt):
        raise ValueError(f"Не удалось сохранить в {target.upper()}.")


def _convert_archive(src, out, target):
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
    else:
        raise ValueError(f"Нельзя преобразовать {ext} в .{target}.")


def _convert_media(src, out, target, ffmpeg):
    args = [ffmpeg, "-hide_banner", "-loglevel", "error", "-y", "-i", str(src)]
    if target in AUDIO_CODECS:
        args += AUDIO_CODECS[target]
    else:
        args += VIDEO_CODECS.get(target, [])
    args.append(str(out))
    flags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
    result = subprocess.run(args, capture_output=True, creationflags=flags)
    if result.returncode != 0:
        message = result.stderr.decode("utf-8", "replace").strip()
        raise RuntimeError(message or "ffmpeg завершился с ошибкой.")


def convert_file(src, target, ffmpeg_path=None):
    """Convert src into target extension and return the output path."""
    out = src.with_name("atlas_" + src.stem + "." + target)
    if out.exists():
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        out = src.with_name(f"atlas_{src.stem}_{stamp}.{target}")
    ext = src.suffix.lower()
    if ext in ARCHIVE_EXT:
        _convert_archive(src, out, target)
    elif ext in IMAGE_EXT:
        _convert_image(src, out, target)
    elif ext in AUDIO_EXT or ext in VIDEO_EXT:
        if not ffmpeg_path:
            raise RuntimeError("Для конвертации медиа требуется ffmpeg.")
        _convert_media(src, out, target, ffmpeg_path)
    elif ext in TEXT_EXT:
        _convert_text(src, out, target)
    else:
        raise ValueError(f"Формат {ext or '—'} не поддерживается.")
    return out


def make_icon(color="#F47B20"):
    from PySide6.QtGui import QPixmap
    pix = QPixmap(64, 64)
    pix.fill(Qt.transparent)
    p = QPainter(pix)
    p.setRenderHint(QPainter.Antialiasing)
    p.setBrush(QColor("#0B0910"))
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
            self.style().unpolish(self)
            self.style().polish(self)

    def dragLeaveEvent(self, event):
        self.setProperty("active", False)
        self.style().unpolish(self)
        self.style().polish(self)

    def dropEvent(self, event):
        paths = [u.toLocalFile() for u in event.mimeData().urls() if u.isLocalFile()]
        self.filesDropped.emit(paths)
        self.setProperty("active", False)
        self.style().unpolish(self)
        self.style().polish(self)

    def mousePressEvent(self, event):
        paths, _ = QFileDialog.getOpenFileNames(self, "Выберите файлы")
        if paths:
            self.filesDropped.emit(paths)



def _pick_modern_font(preferred="Segoe UI"):
    """Pick the freshest installed UI font on Windows 11/10."""
    try:
        families = set(QFontDatabase.families())
        for candidate in (preferred, "Segoe UI Variable Text", "Inter", "Segoe UI"):
            if candidate and candidate in families:
                return candidate
    except Exception:
        pass
    return preferred or "Segoe UI"


def _hex_to_colorref(hex_color):
    c = _safe_color(hex_color, "#0B0C10")
    return (c.blue() << 16) | (c.green() << 8) | c.red()


def apply_dwm_chrome(widget, theme=None):
    """Apply native Windows 11 rounded corners and themed titlebar via DWM."""
    if sys.platform != "win32" or widget is None:
        return
    try:
        hwnd = int(widget.winId())
        if not hwnd:
            return
        t = normalize_theme(theme or CURRENT_THEME)
        bg = _safe_color(t.get("background"), "#0B0C10")
        sidebar = _safe_color(t.get("sidebar"), bg.name())
        border = _safe_color(t.get("border"), "#262A36")
        is_light = bg.lightness() > 140
        dwmapi = ctypes.windll.dwmapi

        # DWMWA_USE_IMMERSIVE_DARK_MODE = 20
        dark_val = ctypes.c_int(0 if is_light else 1)
        dwmapi.DwmSetWindowAttribute(hwnd, 20, ctypes.byref(dark_val), ctypes.sizeof(dark_val))

        # DWMWA_WINDOW_CORNER_PREFERENCE = 33, DWMWCP_ROUND = 2
        corner_val = ctypes.c_int(2)
        dwmapi.DwmSetWindowAttribute(hwnd, 33, ctypes.byref(corner_val), ctypes.sizeof(corner_val))

        # DWMWA_CAPTION_COLOR = 35 (Windows 11)
        cap_val = ctypes.c_int(_hex_to_colorref(bg.name()))
        dwmapi.DwmSetWindowAttribute(hwnd, 35, ctypes.byref(cap_val), ctypes.sizeof(cap_val))

        # DWMWA_BORDER_COLOR = 34 (Windows 11)
        bd_val = ctypes.c_int(_hex_to_colorref(border.name()))
        dwmapi.DwmSetWindowAttribute(hwnd, 34, ctypes.byref(bd_val), ctypes.sizeof(bd_val))

        # DWMWA_TEXT_COLOR = 36 (Windows 11)
        txt = _safe_color(t.get("text"), "#F1F3F7")
        txt_val = ctypes.c_int(_hex_to_colorref(txt.name()))
        dwmapi.DwmSetWindowAttribute(hwnd, 36, ctypes.byref(txt_val), ctypes.sizeof(txt_val))
    except Exception:
        pass


def draw_vector_icon(painter, rect, kind, color, stroke=1.8):
    """Draw crisp geometric Lucide-style stroke icons inside rect."""
    p = painter
    p.save()
    p.setRenderHint(QPainter.Antialiasing)
    pen = QPen(_safe_color(color) if isinstance(color, str) else color, stroke)
    pen.setCapStyle(Qt.RoundCap)
    pen.setJoinStyle(Qt.RoundJoin)
    p.setPen(pen)
    p.setBrush(Qt.NoBrush)

    size = min(rect.width(), rect.height())
    ox = rect.left() + (rect.width() - size) / 2.0
    oy = rect.top() + (rect.height() - size) / 2.0
    s = size / 24.0

    def pt(x, y):
        return QPoint(int(round(ox + x * s)), int(round(oy + y * s)))

    def ptf(x, y):
        return (ox + x * s, oy + y * s)

    if kind == "home":
        path = QPainterPath()
        path.moveTo(*ptf(4, 11))
        path.lineTo(*ptf(12, 4))
        path.lineTo(*ptf(20, 11))
        p.drawPath(path)
        body = QPainterPath()
        body.moveTo(*ptf(6, 10))
        body.lineTo(*ptf(6, 19))
        body.lineTo(*ptf(18, 19))
        body.lineTo(*ptf(18, 10))
        p.drawPath(body)
        door = QPainterPath()
        door.moveTo(*ptf(10, 19))
        door.lineTo(*ptf(10, 14))
        door.lineTo(*ptf(14, 14))
        door.lineTo(*ptf(14, 19))
        p.drawPath(door)
    elif kind == "converter":
        top = QPainterPath()
        top.moveTo(*ptf(4, 9))
        top.lineTo(*ptf(19, 9))
        top.lineTo(*ptf(15.5, 5.5))
        p.drawPath(top)
        bot = QPainterPath()
        bot.moveTo(*ptf(20, 15))
        bot.lineTo(*ptf(5, 15))
        bot.lineTo(*ptf(8.5, 18.5))
        p.drawPath(bot)
    elif kind == "notes":
        p.drawRoundedRect(int(ox + 5 * s), int(oy + 3.5 * s), int(14 * s), int(17 * s), 2.5 * s, 2.5 * s)
        p.drawLine(pt(8.5, 8.5), pt(15.5, 8.5))
        p.drawLine(pt(8.5, 12.2), pt(15.5, 12.2))
        p.drawLine(pt(8.5, 15.9), pt(12.5, 15.9))
    elif kind == "storage":
        top = QPainterPath()
        top.moveTo(*ptf(12, 4))
        top.lineTo(*ptf(20, 8))
        top.lineTo(*ptf(12, 12))
        top.lineTo(*ptf(4, 8))
        top.closeSubpath()
        p.drawPath(top)
        mid = QPainterPath()
        mid.moveTo(*ptf(4, 12))
        mid.lineTo(*ptf(12, 16))
        mid.lineTo(*ptf(20, 12))
        p.drawPath(mid)
        low = QPainterPath()
        low.moveTo(*ptf(4, 16))
        low.lineTo(*ptf(12, 20))
        low.lineTo(*ptf(20, 16))
        p.drawPath(low)
    elif kind in ("dashboard", "settings"):
        # Clean modern sliders icon
        for y, knob_x in ((7, 15), (12, 9), (17, 14)):
            p.drawLine(pt(4.5, y), pt(19.5, y))
            p.setBrush(_safe_color(color) if isinstance(color, str) else color)
            p.drawEllipse(QPoint(int(round(ox + knob_x * s)), int(round(oy + y * s))),
                          max(2, int(round(2.1 * s))), max(2, int(round(2.1 * s))))
            p.setBrush(Qt.NoBrush)
    elif kind == "brand":
        diam = QPainterPath()
        diam.moveTo(*ptf(12, 3))
        diam.lineTo(*ptf(21, 12))
        diam.lineTo(*ptf(12, 21))
        diam.lineTo(*ptf(3, 12))
        diam.closeSubpath()
        p.drawPath(diam)
        inner = QPainterPath()
        inner.moveTo(*ptf(12, 7.5))
        inner.lineTo(*ptf(16.5, 12))
        inner.lineTo(*ptf(12, 16.5))
        inner.lineTo(*ptf(7.5, 12))
        inner.closeSubpath()
        p.drawPath(inner)
    else:
        p.drawEllipse(QPoint(int(round(ox + 12 * s)), int(round(oy + 12 * s))),
                      max(2, int(round(4 * s))), max(2, int(round(4 * s))))
    p.restore()


class VectorIcon(QWidget):
    """Crisp DPI-independent painted icon widget."""

    def __init__(self, kind, color=None, size=22, stroke=1.8, parent=None):
        super().__init__(parent)
        self.kind = kind
        self._color = color
        self._stroke = stroke
        self.setFixedSize(size, size)
        self.setAttribute(Qt.WA_TransparentForMouseEvents)

    def set_color(self, color):
        self._color = color
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        col = self._color if self._color is not None else CURRENT_THEME.get("accent", "#F47B20")
        draw_vector_icon(p, self.rect().adjusted(1, 1, -1, -1), self.kind, col, self._stroke)
        p.end()


class AmbientCanvas(QWidget):
    """Main content backdrop with a subtle modern radial accent glow."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("mainContent")

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        bg = _safe_color(CURRENT_THEME.get("background"), "#0B0C10")
        accent = _safe_color(CURRENT_THEME.get("accent"), "#F47B20")
        is_light = bg.lightness() > 140
        p.fillRect(self.rect(), bg)

        # Soft ambient glow top-right
        g1 = QRadialGradient(self.width() * 0.88, -30, max(280, self.width() * 0.55))
        g1.setColorAt(0.0, QColor(accent.red(), accent.green(), accent.blue(), 18 if is_light else 34))
        g1.setColorAt(0.55, QColor(accent.red(), accent.green(), accent.blue(), 6 if is_light else 10))
        g1.setColorAt(1.0, QColor(accent.red(), accent.green(), accent.blue(), 0))
        p.fillRect(self.rect(), g1)

        # Ultra-subtle secondary glow bottom-left
        g2 = QRadialGradient(self.width() * 0.12, self.height() * 0.95, max(220, self.width() * 0.42))
        g2.setColorAt(0.0, QColor(accent.red(), accent.green(), accent.blue(), 10 if is_light else 18))
        g2.setColorAt(1.0, QColor(accent.red(), accent.green(), accent.blue(), 0))
        p.fillRect(self.rect(), g2)
        p.end()


def make_nav_icon(kind, color_hex, size=18):
    from PySide6.QtGui import QPixmap
    pix = QPixmap(size * 2, size * 2)
    pix.fill(Qt.transparent)
    p = QPainter(pix)
    draw_vector_icon(p, QRect(2, 2, size * 2 - 4, size * 2 - 4), kind, color_hex, stroke=3.0)
    p.end()
    pix.setDevicePixelRatio(2.0)
    return QIcon(pix)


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
        apply_dwm_chrome(self, CURRENT_THEME)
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

class UpdateCheckWorker(QObject):
    finished = Signal(object)

    def __init__(self, config):
        super().__init__()
        self.config = config

    def run(self):
        try:
            self.finished.emit(check_for_update(self.config))
        except Exception as exc:
            log_error("Update check failed: " + repr(exc))
            self.finished.emit(None)


class UpdateApplyWorker(QObject):
    finished = Signal(bool, str)

    def __init__(self, info):
        super().__init__()
        self.info = info

    def run(self):
        try:
            self.finished.emit(True, f"обновлено файлов: {apply_update(self.info)}")
        except Exception as exc:
            log_error("Update failed: " + repr(exc))
            self.finished.emit(False, str(exc))


class UpdateDialog(AnimatedDialog):
    def __init__(self, info, parent=None):
        super().__init__(parent)
        self.info = info
        self._thread = None
        self._worker = None

        self.setWindowTitle("ATLAS · Обновление")
        self.setMinimumSize(560, 420)
        self.setModal(True)

        root = QVBoxLayout(self)
        root.setContentsMargins(26, 24, 26, 22)
        root.setSpacing(14)

        title = QLabel("Доступно обновление")
        title.setObjectName("heading")
        root.addWidget(title)

        versions = QLabel(f"{__version__}   →   {info['version']}")
        versions.setObjectName("pill")
        root.addWidget(versions, 0, Qt.AlignLeft)

        notes = QTextEdit()
        notes.setReadOnly(True)
        notes.setPlainText(info.get("notes") or "Список изменений не указан.")
        notes.setMinimumHeight(150)
        root.addWidget(notes, 1)

        self.status = QLabel("Обновятся файлы приложения. Настройки, заметки "
                             "и хранилище останутся на месте.")
        self.status.setObjectName("hint")
        self.status.setWordWrap(True)
        root.addWidget(self.status)

        self.progress = QProgressBar()
        self.progress.setRange(0, 0)
        self.progress.setVisible(False)
        root.addWidget(self.progress)

        row = QHBoxLayout()
        row.addStretch()
        self.later_btn = QPushButton("Позже")
        self.later_btn.setObjectName("subtle")
        self.later_btn.clicked.connect(self.reject)
        self.update_btn = QPushButton("Обновить  →")
        self.update_btn.setObjectName("primary")
        self.update_btn.clicked.connect(self.start_update)
        row.addWidget(self.later_btn)
        row.addWidget(self.update_btn)
        root.addLayout(row)

    def start_update(self):
        self.update_btn.setEnabled(False)
        self.later_btn.setEnabled(False)
        self.progress.setVisible(True)
        self.status.setText("Скачивание и распаковка…")

        worker = UpdateApplyWorker(self.info)
        thread = QThread(self)
        worker.moveToThread(thread)
        thread.started.connect(worker.run)
        worker.finished.connect(self._done)
        worker.finished.connect(thread.quit)
        thread.finished.connect(thread.deleteLater)
        self._worker = worker
        self._thread = thread
        thread.start()

    def _done(self, ok, message):
        self.progress.setVisible(False)
        if ok:
            if self.info.get("commit"):
                try:
                    cfg = load_config()
                    cfg["update_commit"] = self.info["commit"]
                    save_config(cfg)
                except Exception as exc:
                    log_error("Saving update_commit failed: " + repr(exc))
            self.status.setText(f"Готово — {message}. Перезапуск…")
            QTimer.singleShot(900, restart_app)
        else:
            self.status.setText(f"Не удалось обновиться: {message}")
            self.update_btn.setEnabled(True)
            self.later_btn.setEnabled(True)



class ConvertWorker(QObject):
    finished = Signal(bool, str)

    def __init__(self, task):
        super().__init__()
        self.task = task

    def run(self):
        try:
            self.finished.emit(True, str(self.task()))
        except Exception as exc:
            self.finished.emit(False, str(exc))


class ConverterDialog(AnimatedDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("ATLAS · Конвертации")
        self.setMinimumSize(620, 580)
        self.setModal(False)
        self.files = []
        self._thread = None
        self._worker = None
        self.ffmpeg = find_ffmpeg()

        root = QVBoxLayout(self)
        root.setContentsMargins(26, 24, 26, 24)
        root.setSpacing(14)

        heading = QLabel("Конвертации")
        heading.setObjectName("heading")
        root.addWidget(heading)
        desc = QLabel("Документы, изображения, архивы, аудио и видео. "
                      "Для медиа нужен ffmpeg — из видео можно вытащить только звук.")
        desc.setObjectName("muted")
        desc.setWordWrap(True)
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
        self.format_box.setEnabled(False)
        row2.addWidget(self.format_box, 1)
        root.addLayout(row2)

        self.ffmpeg_hint = QLabel()
        self.ffmpeg_hint.setObjectName("hint")
        self.ffmpeg_hint.setWordWrap(True)
        root.addWidget(self.ffmpeg_hint)
        self._update_ffmpeg_hint()

        self.progress = QProgressBar()
        self.progress.setRange(0, 0)
        self.progress.setVisible(False)
        root.addWidget(self.progress)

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

    def _update_ffmpeg_hint(self):
        if self.ffmpeg:
            self.ffmpeg_hint.setText(f"ffmpeg: {self.ffmpeg}")
        else:
            self.ffmpeg_hint.setText(
                "ffmpeg не найден — видео и аудио недоступны. "
                "Положите ffmpeg.exe рядом с ATLAS или добавьте его в PATH.")

    def add_files(self, paths):
        valid = [Path(p) for p in paths if Path(p).is_file()]
        if not valid:
            return
        self.files = [valid[0]]
        self.file_label.setText(valid[0].name)
        self.file_label.setToolTip(str(valid[0]))
        self._populate_formats(valid[0])

    def _populate_formats(self, path):
        self.format_box.clear()
        targets = conversion_targets(path)
        if not targets:
            self.format_box.setEnabled(False)
            self.status.setText(f"Формат {path.suffix or '—'} не поддерживается.")
            return
        for target in targets:
            self.format_box.addItem(target.upper(), target)
        self.format_box.setEnabled(True)
        self.status.setText(f"Доступно вариантов: {len(targets)}. Выберите формат.")

    def convert(self):
        if not self.files:
            QMessageBox.information(self, "ATLAS", "Сначала добавьте файл.")
            return
        if self._thread is not None:
            return
        src = self.files[0]
        target = self.format_box.currentData()
        if not target:
            QMessageBox.warning(self, "Формат не выбран", "Выберите целевой формат.")
            return
        if (src.suffix.lower() in AUDIO_EXT or src.suffix.lower() in VIDEO_EXT) and not self.ffmpeg:
            QMessageBox.critical(
                self, "Нужен ffmpeg",
                "Для конвертации видео и аудио требуется ffmpeg.\n\n"
                "Скачайте сборку с ffmpeg.org и положите ffmpeg.exe рядом с ATLAS "
                "или добавьте его в PATH.")
            return

        self.convert_btn.setEnabled(False)
        self.progress.setVisible(True)
        self.status.setText(f"Конвертация в {target.upper()}…")

        worker = ConvertWorker(lambda: convert_file(src, target, self.ffmpeg))
        thread = QThread(self)
        worker.moveToThread(thread)
        thread.started.connect(worker.run)
        worker.finished.connect(self._on_finished)
        worker.finished.connect(thread.quit)
        thread.finished.connect(thread.deleteLater)
        thread.finished.connect(self._reset_thread)
        self._worker = worker
        self._thread = thread
        thread.start()

    def _on_finished(self, ok, message):
        self.progress.setVisible(False)
        self.convert_btn.setEnabled(True)
        if ok:
            self.status.setText(f"Готово: {message}")
            QMessageBox.information(self, "Конвертация завершена", f"Файл сохранён:\n{message}")
        else:
            self.status.setText("Ошибка конвертации.")
            QMessageBox.critical(self, "Ошибка конвертации", message)

    def _reset_thread(self):
        self._thread = None
        self._worker = None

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
        actions.addWidget(add)
        actions.addStretch()
        actions.addWidget(clear)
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
        if paths:
            self.add_files(paths)

    def add_files(self, paths):
        added = 0
        for raw in paths:
            src = Path(raw)
            if not src.is_file():
                continue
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
        files = sorted([p for p in STORAGE_DIR.iterdir() if p.is_file()],
                       key=lambda p: p.stat().st_mtime, reverse=True)
        for path in files:
            item = QListWidgetItem(
                f"  ◈   {path.name}\n       {human_size(path.stat().st_size)}  ·  "
                f"{datetime.fromtimestamp(path.stat().st_mtime):%d.%m.%Y %H:%M}")
            item.setData(Qt.UserRole, str(path))
            item.setSizeHint(QSize(100, 57))
            self.list.addItem(item)
        self.count.setText(f"{len(files)} объектов")

    def remove_selected(self):
        item = self.list.currentItem()
        if not item:
            return
        path = Path(item.data(Qt.UserRole))
        try:
            path.unlink()
        except Exception as exc:
            QMessageBox.warning(self, "Ошибка", str(exc))
        self.refresh()

    def clear_storage(self):
        if QMessageBox.question(self, "Очистить хранилище", "Удалить все файлы с полки?") != QMessageBox.Yes:
            return
        for p in STORAGE_DIR.iterdir():
            if p.is_file():
                try:
                    p.unlink()
                except OSError:
                    pass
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
        self.setAttribute(Qt.WA_NoSystemBackground)
        self.setFixedSize(self.SIZE, self.SIZE)
        self.setMouseTracking(True)
        self.config = config
        self.hover = -1
        self.buttons = []
        self._paths = {}
        self._hover_values = []
        self._scale = 1.0

        self._font_icon = QFont("Segoe UI Symbol", 20)
        self._font_icon_active = QFont("Segoe UI Symbol", 22)
        self._font_label = QFont("Segoe UI", 8, QFont.DemiBold)
        self._font_title = QFont("Segoe UI", 10, QFont.Bold)
        self._font_sub = QFont("Segoe UI", 6, QFont.DemiBold)

        self.anim = QPropertyAnimation(self, b"windowOpacity", self)
        self.anim.setDuration(180)
        self.anim.setEasingCurve(QEasingCurve.OutCubic)
        self._closing = False
        self.anim.finished.connect(self._hide_after_fade)

        self.scale_anim = QPropertyAnimation(self, b"scale", self)
        self.scale_anim.setDuration(240)
        self.scale_anim.setEasingCurve(QEasingCurve.OutBack)

        self._ease_timer = QTimer(self)
        self._ease_timer.setInterval(16)
        self._ease_timer.timeout.connect(self._ease_step)

    def get_scale(self):
        return self._scale

    def set_scale(self, value):
        self._scale = float(value)
        self.update()

    scale = Property(float, get_scale, set_scale)

    def build_buttons(self):
        self.buttons = [x for x in self.config.get("items", []) if x.get("enabled", True)]
        self._hover_values = [0.0] * len(self.buttons)
        self._paths = {}
        self.hover = -1

    def _sector_paths(self, count):
        cached = self._paths.get(count)
        if cached is not None:
            return cached
        step = 360.0 / count
        paths = [self.sector_path(-90 + i * step + 2.4, -90 + (i + 1) * step - 2.4)
                 for i in range(count)]
        self._paths[count] = paths
        return paths

    def _ease_step(self):
        settled = True
        for i, current in enumerate(self._hover_values):
            target = 1.0 if i == self.hover else 0.0
            delta = target - current
            if abs(delta) > 0.012:
                self._hover_values[i] = current + delta * 0.26
                settled = False
            else:
                self._hover_values[i] = target
        self.update()
        if settled:
            self._ease_timer.stop()

    def show_at_cursor(self):
        self.build_buttons()
        screen = QApplication.screenAt(QCursor.pos()) or QApplication.primaryScreen()
        geo = screen.availableGeometry() if screen else QApplication.primaryScreen().availableGeometry()
        x = geo.left() + (geo.width() - self.SIZE) // 2
        y = geo.top() + (geo.height() - self.SIZE) // 2
        self.move(x, y)
        self._closing = False
        self.anim.stop()
        self.scale_anim.stop()
        self.setWindowOpacity(0.0)
        self.set_scale(0.86)
        self.show()
        self.raise_()
        self.activateWindow()
        self.anim.setStartValue(0.0)
        self.anim.setEndValue(1.0)
        self.anim.start()
        self.scale_anim.setStartValue(0.86)
        self.scale_anim.setEndValue(1.0)
        self.scale_anim.start()

    def fade_close(self):
        if self._closing or not self.isVisible():
            return
        self._closing = True
        self._ease_timer.stop()
        self.anim.stop()
        self.anim.setStartValue(self.windowOpacity())
        self.anim.setEndValue(0.0)
        self.anim.start()
        self.scale_anim.stop()
        self.scale_anim.setStartValue(self._scale)
        self.scale_anim.setEndValue(0.92)
        self.scale_anim.start()

    def _hide_after_fade(self):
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
            return QPoint(int(c + math.cos(a) * r), int(c + math.sin(a) * r))

        path.moveTo(point(outer, start_deg))
        steps = max(8, int((end_deg - start_deg) / 4))
        for j in range(1, steps + 1):
            path.lineTo(point(outer, start_deg + (end_deg - start_deg) * j / steps))
        for j in range(steps, -1, -1):
            path.lineTo(point(inner, start_deg + (end_deg - start_deg) * j / steps))
        path.closeSubpath()
        return path

    def paintEvent(self, event):
        import math
        p = QPainter(self)
        try:
            p.setRenderHint(QPainter.Antialiasing)
            c = self.CENTER
            if abs(self._scale - 1.0) > 0.001:
                p.translate(c, c)
                p.scale(self._scale, self._scale)
                p.translate(-c, -c)

            theme = theme_of(self.config)
            accent = _safe_color(theme.get("accent"))
            surface = _safe_color(theme.get("surface_alt"), "#171320")
            text_color = _safe_color(theme.get("text"), "#E9E4F0")
            n = len(self.buttons)

            glow = QRadialGradient(c, c, self.OUTER + 24)
            glow.setColorAt(0.0, QColor(accent.red(), accent.green(), accent.blue(), 40))
            glow.setColorAt(0.72, QColor(accent.red(), accent.green(), accent.blue(), 16))
            glow.setColorAt(1.0, QColor(accent.red(), accent.green(), accent.blue(), 0))
            p.setPen(Qt.NoPen)
            p.setBrush(glow)
            p.drawEllipse(5, 5, self.SIZE - 10, self.SIZE - 10)

            if n:
                paths = self._sector_paths(n)
                step = 360.0 / n
                for i, item in enumerate(self.buttons):
                    t = self._hover_values[i] if i < len(self._hover_values) else 0.0
                    path = paths[i]
                    mid = math.radians(-90 + (i + 0.5) * step)

                    bg_col = _safe_color(theme.get("background"), "#0B0C10")
                    is_light = bg_col.lightness() > 140
                    depth_col = QColor("#FFFFFF") if is_light else QColor("#000000")

                    grad = QLinearGradient(0, 0, self.SIZE, self.SIZE)
                    base_a = _mix(surface, bg_col, 0.20) if is_light else _mix(surface, depth_col, 0.08)
                    base_b = _mix(surface, bg_col, 0.45) if is_light else _mix(surface, depth_col, 0.28 - 0.08 * t)
                    grad.setColorAt(0.0, _mix(base_a, accent, (0.20 if is_light else 0.28) * t))
                    grad.setColorAt(1.0, _mix(base_b, accent, (0.08 if is_light else 0.10) * t))
                    p.setBrush(grad)
                    edge = QColor(accent.red(), accent.green(), accent.blue(), int((65 if is_light else 85) + 150 * t))
                    p.setPen(QPen(edge, 1.1 + 0.6 * t))
                    p.drawPath(path)

                    if t > 0.02:
                        halo = QRadialGradient(float(c + math.cos(mid) * 86),
                                               float(c + math.sin(mid) * 86), 82)
                        halo.setColorAt(0, QColor(accent.red(), accent.green(), accent.blue(), int((55 if is_light else 78) * t)))
                        halo.setColorAt(1, QColor(accent.red(), accent.green(), accent.blue(), 0))
                        p.save()
                        p.setClipPath(path)
                        p.setPen(Qt.NoPen)
                        p.setBrush(halo)
                        p.drawEllipse(c - self.OUTER, c - self.OUTER, self.OUTER * 2, self.OUTER * 2)
                        p.restore()
                        p.setBrush(grad)
                        p.setPen(QPen(edge, 1.1 + 0.6 * t))
                        p.drawPath(path)

                    r = 95 + 4 * t
                    x = c + math.cos(mid) * r
                    y = c + math.sin(mid) * r
                    icon_rect = QRect(int(x - 27), int(y - 31), 54, 38)
                    label_rect = QRect(int(x - 61), int(y + 8), 122, 30)
                    p.setPen(_mix(_mix(text_color, surface, 0.25), text_color, t))
                    p.setFont(self._font_icon_active if t > 0.5 else self._font_icon)
                    p.drawText(icon_rect, Qt.AlignCenter, item.get("icon", "•"))
                    active_label = accent if is_light else _mix(accent, QColor("#FFFFFF"), 0.42)
                    p.setPen(_mix(_mix(text_color, surface, 0.35), active_label, t))
                    p.setFont(self._font_label)
                    p.drawText(label_rect, Qt.AlignHCenter | Qt.AlignTop, item.get("name", "Раздел"))

            bg_col = _safe_color(theme.get("background"), "#0B0C10")
            is_light = bg_col.lightness() > 140
            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(QColor(accent.red(), accent.green(), accent.blue(), 70), 1.0))
            p.drawEllipse(c - self.OUTER - 3, c - self.OUTER - 3, (self.OUTER + 3) * 2, (self.OUTER + 3) * 2)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(accent.red(), accent.green(), accent.blue(), 230))
            p.drawEllipse(c - 3, c - self.OUTER - 5, 6, 6)

            hub_base = _mix(surface, QColor("#FFFFFF"), 0.35) if is_light else _mix(surface, QColor("#000000"), 0.42)
            hub = QRadialGradient(c, c - 14, 60)
            hub.setColorAt(0.0, _mix(hub_base, accent, 0.14))
            hub.setColorAt(1.0, hub_base)
            p.setBrush(hub)
            p.setPen(QPen(QColor(accent.red(), accent.green(), accent.blue(), 165), 1.5))
            p.drawEllipse(c - 47, c - 47, 94, 94)
            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(QColor(accent.red(), accent.green(), accent.blue(), 95), 1.0))
            p.drawEllipse(c - 40, c - 40, 80, 80)
            p.setPen(text_color)
            p.setFont(self._font_title)
            p.drawText(QRect(c - 38, c - 13, 76, 25), Qt.AlignCenter, "ATLAS")
            p.setPen(_mix(text_color, surface, 0.45))
            p.setFont(self._font_sub)
            p.drawText(QRect(c - 38, c + 10, 76, 14), Qt.AlignCenter, "QUICK ACCESS")
        finally:
            p.end()

    def hit_test(self, pos):
        import math
        dx, dy = pos.x() - self.CENTER, pos.y() - self.CENTER
        radius = math.hypot(dx, dy)
        n = len(self.buttons)
        if not n or radius < self.INNER or radius > self.OUTER:
            return -1
        angle = (math.degrees(math.atan2(dy, dx)) + 90) % 360
        idx = int(angle / (360.0 / n))
        return idx if 0 <= idx < n else -1

    def _set_hover(self, idx):
        if idx == self.hover:
            return
        self.hover = idx
        if not self._ease_timer.isActive():
            self._ease_timer.start()

    def mouseMoveEvent(self, event):
        self._set_hover(self.hit_test(event.position().toPoint()))

    def leaveEvent(self, event):
        self._set_hover(-1)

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
        self._previous_value = self._hotkey_value
        self.setCursor(Qt.PointingHandCursor)
        self.setPlaceholderText("Нажмите, чтобы назначить комбинацию")
        self.setToolTip("Нажмите на поле: старый бинд будет очищен. Затем нажмите новую комбинацию.")
        self.setText(self._format_value(self._hotkey_value))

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
            0x08: "backspace", 0x09: "tab", 0x0D: "enter", 0x1B: "esc", 0x20: "space",
            0x21: "pageup", 0x22: "pagedown", 0x23: "end", 0x24: "home",
            0x25: "left", 0x26: "up", 0x27: "right", 0x28: "down",
            0x2C: "printscreen", 0x2D: "insert", 0x2E: "delete", 0x13: "pause",
            0x14: "capslock", 0x90: "numlock", 0x91: "scrolllock",
            0x6A: "numpadmultiply", 0x6B: "numpadplus", 0x6D: "numpadminus",
            0x6E: "numpaddecimal", 0x6F: "numpaddivide",
            0xBA: "semicolon", 0xBB: "equal", 0xBC: "comma", 0xBD: "minus",
            0xBE: "period", 0xBF: "slash", 0xC0: "grave", 0xDB: "leftbracket",
            0xDC: "backslash", 0xDD: "rightbracket", 0xDE: "apostrophe",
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
            "space": "Space", "tab": "Tab", "enter": "Enter", "esc": "Esc", "escape": "Esc",
            "insert": "Insert", "delete": "Delete", "home": "Home", "end": "End",
            "backspace": "Backspace", "pageup": "Page Up", "pagedown": "Page Down",
            "left": "←", "up": "↑", "right": "→", "down": "↓", "printscreen": "Print Screen",
            "pause": "Pause", "capslock": "Caps Lock", "numlock": "Num Lock", "scrolllock": "Scroll Lock",
            "semicolon": ";", "equal": "=", "comma": ",", "minus": "-", "period": ".",
            "slash": "/", "grave": "`", "leftbracket": "[", "backslash": "\\",
            "rightbracket": "]", "apostrophe": "'", "numpadmultiply": "Num *", "numpadplus": "Num +",
            "numpadminus": "Num −", "numpaddecimal": "Num .", "numpaddivide": "Num /",
        }
        labels = []
        for part in parts:
            if part in aliases:
                labels.append(aliases[part])
            elif part.startswith("vk_"):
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
                hkl = user32.LoadKeyboardLayoutW("00000409", 0x00000080)
                vk = int(user32.MapVirtualKeyExW(scan, 3, hkl))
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
            if not self._armed:
                self._previous_value = self._hotkey_value
            self._armed = True
            self._hotkey_value = ""
            self.clear()
            self.setPlaceholderText("ОЖИДАНИЕ НОВОЙ КЛАВИШИ…")
            event.accept()
            return
        super().mousePressEvent(event)

    def focusOutEvent(self, event):
        if self._armed and not self._hotkey_value and self._previous_value:
            self._hotkey_value = self._previous_value
            self.setText(self._format_value(self._hotkey_value))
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
        if mods & Qt.ControlModifier:
            parts.append("ctrl")
        if mods & Qt.AltModifier:
            parts.append("alt")
        if mods & Qt.ShiftModifier:
            parts.append("shift")
        if mods & Qt.MetaModifier:
            parts.append("win")
        if not parts:
            self.setText("Удерживайте Ctrl / Alt / Shift / Win")
            self.setPlaceholderText("Затем нажмите основную клавишу")
            event.accept()
            return
        token = self._token_from_vk(vk)
        self._hotkey_value = "+".join(parts + [token])
        self._previous_value = self._hotkey_value
        self.setText(self._format_value(self._hotkey_value))
        self._armed = False
        self.setPlaceholderText("Нажмите, чтобы переназначить")
        event.accept()

    def value(self):
        return self._hotkey_value


class GarlandWidget(QWidget):
    """Sleek minimal ambient accent line at the top of the workspace."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(16)
        self.setAttribute(Qt.WA_TranslucentBackground)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w = self.width()
        accent = _safe_color(CURRENT_THEME.get("accent"), "#F47B20")
        line = QLinearGradient(0, 0, w, 0)
        line.setColorAt(0.0, QColor(accent.red(), accent.green(), accent.blue(), 0))
        line.setColorAt(0.25, QColor(accent.red(), accent.green(), accent.blue(), 110))
        line.setColorAt(0.55, QColor(accent.red(), accent.green(), accent.blue(), 180))
        line.setColorAt(1.0, QColor(accent.red(), accent.green(), accent.blue(), 0))
        p.setPen(Qt.NoPen)
        p.setBrush(line)
        p.drawRoundedRect(0, 7, w, 2, 1, 1)
        p.end()


class Toast(QFrame):
    """Compact bottom-right notification with a red marker."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("toast")
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(14, 11, 18, 11)
        lay.setSpacing(10)
        self.dot = QLabel()
        self.dot.setObjectName("toastDot")
        self.dot.setFixedSize(10, 10)
        self.text = QLabel("")
        self.text.setObjectName("toastText")
        lay.addWidget(self.dot, 0, Qt.AlignVCenter)
        lay.addWidget(self.text)
        self.hide()

        self._effect = QGraphicsOpacityEffect(self)
        self._effect.setOpacity(0.0)
        self.setGraphicsEffect(self._effect)

        self._fade = QPropertyAnimation(self._effect, b"opacity", self)
        self._fade.setDuration(200)
        self._fade.setEasingCurve(QEasingCurve.OutCubic)

        self._slide = QPropertyAnimation(self, b"pos", self)
        self._slide.setDuration(240)
        self._slide.setEasingCurve(QEasingCurve.OutCubic)

        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self.hide_animated)

    def show_message(self, message, ms=3400):
        self.text.setText(message)
        self.adjustSize()
        self.reposition()
        target = self.pos()
        self.move(target.x(), target.y() + 16)
        self.show()
        self.raise_()
        self._fade.stop()
        self._fade.setStartValue(self._effect.opacity())
        self._fade.setEndValue(1.0)
        self._fade.start()
        self._slide.stop()
        self._slide.setStartValue(self.pos())
        self._slide.setEndValue(target)
        self._slide.start()
        self._timer.start(ms)

    def hide_animated(self):
        self._timer.stop()
        self._fade.stop()
        self._fade.setStartValue(self._effect.opacity())
        self._fade.setEndValue(0.0)
        self._fade.finished.connect(self._after_hide)
        self._fade.start()

    def _after_hide(self):
        try:
            self._fade.finished.disconnect(self._after_hide)
        except (RuntimeError, TypeError):
            pass
        self.hide()

    def reposition(self):
        parent = self.parentWidget()
        if parent is None:
            return
        self.move(max(16, (parent.width() - self.width()) // 2),
                  max(16, parent.height() - self.height() - 26))

class SectionCard(QFrame):
    """Modern glass-style quick-access card with vector icon and smooth hover glow."""

    activated = Signal(str)

    def __init__(self, item, value_text, height=136, parent=None):
        super().__init__(parent)
        self.setObjectName("sectionCard")
        self.setCursor(Qt.PointingHandCursor)
        self.setMinimumHeight(int(height))
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        self.kind = item.get("kind", "")
        self._hover_t = 0.0
        self._hover_anim = QPropertyAnimation(self, b"hoverT", self)
        self._hover_anim.setDuration(170)
        self._hover_anim.setEasingCurve(QEasingCurve.OutCubic)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(20, 18, 20, 18)
        lay.setSpacing(8)

        top = QHBoxLayout()
        top.setSpacing(10)
        icon_chip = QFrame()
        icon_chip.setObjectName("cardIcon")
        icon_chip.setFixedSize(42, 42)
        chip_lay = QVBoxLayout(icon_chip)
        chip_lay.setContentsMargins(0, 0, 0, 0)
        chip_lay.setAlignment(Qt.AlignCenter)
        self._icon = VectorIcon(self.kind, size=22, stroke=1.9)
        chip_lay.addWidget(self._icon)
        top.addWidget(icon_chip)
        top.addStretch()
        badge = QLabel("АКТИВНО" if item.get("enabled", True) else "СКРЫТО")
        badge.setObjectName("cardBadge" if item.get("enabled", True) else "cardBadgeOff")
        top.addWidget(badge)
        lay.addLayout(top)
        lay.addStretch()

        name = QLabel(item.get("name", "Раздел"))
        name.setObjectName("cardTitle")
        lay.addWidget(name)

        meta_row = QHBoxLayout()
        value = QLabel(value_text)
        value.setObjectName("cardValue")
        meta_row.addWidget(value, 1)
        self._arrow = QLabel("↗")
        self._arrow.setObjectName("cardArrow")
        meta_row.addWidget(self._arrow)
        lay.addLayout(meta_row)

    def get_hover_t(self):
        return self._hover_t

    def set_hover_t(self, val):
        self._hover_t = float(val)
        self.update()

    hoverT = Property(float, get_hover_t, set_hover_t)

    def enterEvent(self, event):
        self._hover_anim.stop()
        self._hover_anim.setStartValue(self._hover_t)
        self._hover_anim.setEndValue(1.0)
        self._hover_anim.start()
        super().enterEvent(event)

    def leaveEvent(self, event):
        self._hover_anim.stop()
        self._hover_anim.setStartValue(self._hover_t)
        self._hover_anim.setEndValue(0.0)
        self._hover_anim.start()
        super().leaveEvent(event)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        t = self._hover_t
        rect = self.rect().adjusted(1, 1, -1, -1)
        radius = max(4, round(16 * max(0.0, float(CURRENT_THEME.get("radius", 14)) / 14.0)))
        bg = _safe_color(CURRENT_THEME.get("background"), "#0B0C10")
        surface = _safe_color(CURRENT_THEME.get("surface"), "#13151B")
        surface_alt = _safe_color(CURRENT_THEME.get("surface_alt"), "#191C24")
        border = _safe_color(CURRENT_THEME.get("border"), "#262A36")
        accent = _safe_color(CURRENT_THEME.get("accent"), "#F47B20")
        is_light = bg.lightness() > 140

        grad = QLinearGradient(rect.left(), rect.top(), rect.right(), rect.bottom())
        c_top = _mix(surface_alt, accent, (0.04 if is_light else 0.09) * t)
        c_bot = _mix(surface, bg, 0.22 if not is_light else 0.06)
        if is_light:
            c_top = _mix(QColor("#FFFFFF"), accent, 0.05 * t)
        grad.setColorAt(0.0, c_top)
        grad.setColorAt(1.0, c_bot)

        clip = QPainterPath()
        clip.addRoundedRect(rect, radius, radius)
        p.fillPath(clip, grad)

        # Subtle corner accent bloom on hover
        if t > 0.02:
            bloom = QRadialGradient(rect.left() + 28, rect.top() + 28, 120)
            bloom.setColorAt(0.0, QColor(accent.red(), accent.green(), accent.blue(), int((26 if is_light else 42) * t)))
            bloom.setColorAt(1.0, QColor(accent.red(), accent.green(), accent.blue(), 0))
            p.save()
            p.setClipPath(clip)
            p.fillRect(rect, bloom)
            p.restore()

        # Crisp border + glass top highlight
        bd_color = _mix(border, accent, 0.65 * t)
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(bd_color, 1.0 + 0.35 * t))
        p.drawRoundedRect(rect, radius, radius)
        if not is_light:
            p.setPen(QPen(QColor(255, 255, 255, int(18 + 20 * t)), 1.0))
            p.drawLine(rect.left() + radius, rect.top() + 1, rect.right() - radius, rect.top() + 1)

        if hasattr(self, "_icon"):
            icon_col = accent if t > 0.3 else _mix(accent, QColor("#FFFFFF"), 0.22 if not is_light else 0.0)
            self._icon.set_color(icon_col)
        p.end()

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.activated.emit(self.kind)
        super().mousePressEvent(event)

class ColorSquare(QWidget):
    """Saturation / value field of the colour picker."""

    changed = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(250, 170)
        self.setCursor(Qt.CrossCursor)
        self._h = 0.08
        self._s = 1.0
        self._v = 1.0

    def set_color(self, color):
        if not isinstance(color, QColor) or not color.isValid():
            return
        h, s, v, _ = color.getHsvF()
        self._h = 0.0 if h < 0 else h
        self._s, self._v = s, v
        self.update()

    def set_hue(self, hue):
        self._h = max(0.0, min(0.999, hue))
        self.update()

    def color(self):
        return QColor.fromHsvF(self._h, self._s, self._v)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        rect = self.rect().adjusted(0, 0, -1, -1)
        clip = QPainterPath()
        clip.addRoundedRect(rect, 10, 10)
        p.setClipPath(clip)
        hue = QColor.fromHsvF(self._h, 1.0, 1.0)
        horizontal = QLinearGradient(rect.topLeft(), rect.topRight())
        horizontal.setColorAt(0.0, QColor("#FFFFFF"))
        horizontal.setColorAt(1.0, hue)
        p.fillRect(rect, horizontal)
        vertical = QLinearGradient(rect.topLeft(), rect.bottomLeft())
        vertical.setColorAt(0.0, QColor(0, 0, 0, 0))
        vertical.setColorAt(1.0, QColor(0, 0, 0, 255))
        p.fillRect(rect, vertical)
        p.setClipping(False)
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QColor(255, 255, 255, 55), 1))
        p.drawRoundedRect(rect, 10, 10)
        x = rect.left() + self._s * rect.width()
        y = rect.top() + (1.0 - self._v) * rect.height()
        p.setPen(QPen(QColor(0, 0, 0, 170), 3))
        p.drawEllipse(QPoint(int(x), int(y)), 7, 7)
        p.setPen(QPen(QColor("#FFFFFF"), 2))
        p.drawEllipse(QPoint(int(x), int(y)), 7, 7)
        p.end()

    def _apply(self, pos):
        rect = self.rect().adjusted(0, 0, -1, -1)
        self._s = min(1.0, max(0.0, (pos.x() - rect.left()) / max(1, rect.width())))
        self._v = 1.0 - min(1.0, max(0.0, (pos.y() - rect.top()) / max(1, rect.height())))
        self.update()
        self.changed.emit()

    def mousePressEvent(self, event):
        self._apply(event.position().toPoint())

    def mouseMoveEvent(self, event):
        if event.buttons() & Qt.LeftButton:
            self._apply(event.position().toPoint())


class HueBar(QWidget):
    """Horizontal hue strip of the colour picker."""

    changed = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(20)
        self.setCursor(Qt.PointingHandCursor)
        self._h = 0.08

    def set_hue(self, hue):
        self._h = max(0.0, min(0.999, hue))
        self.update()

    def hue(self):
        return self._h

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        rect = self.rect().adjusted(0, 0, -1, -1)
        clip = QPainterPath()
        clip.addRoundedRect(rect, 9, 9)
        p.setClipPath(clip)
        gradient = QLinearGradient(rect.topLeft(), rect.topRight())
        for i in range(7):
            gradient.setColorAt(i / 6.0, QColor.fromHsvF(i / 6.0 * 0.999, 1.0, 1.0))
        p.fillRect(rect, gradient)
        p.setClipping(False)
        x = rect.left() + self._h * rect.width()
        p.setBrush(Qt.NoBrush)
        p.setPen(QPen(QColor(0, 0, 0, 150), 3))
        p.drawRoundedRect(QRect(int(x) - 4, rect.top() + 1, 8, rect.height() - 2), 4, 4)
        p.setPen(QPen(QColor("#FFFFFF"), 2))
        p.drawRoundedRect(QRect(int(x) - 4, rect.top() + 1, 8, rect.height() - 2), 4, 4)
        p.end()

    def _apply(self, pos):
        rect = self.rect()
        self._h = max(0.0, min(0.999, (pos.x() - rect.left()) / max(1, rect.width())))
        self.update()
        self.changed.emit()

    def mousePressEvent(self, event):
        self._apply(event.position().toPoint())

    def mouseMoveEvent(self, event):
        if event.buttons() & Qt.LeftButton:
            self._apply(event.position().toPoint())


class InlineColorPicker(QFrame):
    """Colour picker embedded directly into the appearance page."""

    colorChanged = Signal(QColor)
    finished = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("inlinePicker")
        self._color = QColor("#F47B20")

        root = QVBoxLayout(self)
        root.setContentsMargins(14, 12, 14, 12)
        root.setSpacing(10)

        head = QHBoxLayout()
        self.title = QLabel("Палитра")
        self.title.setObjectName("rowLabel")
        head.addWidget(self.title)
        head.addStretch()
        self.hex_badge = QLabel()
        self.hex_badge.setObjectName("pill")
        head.addWidget(self.hex_badge)
        root.addLayout(head)

        body = QHBoxLayout()
        body.setSpacing(14)

        left = QVBoxLayout()
        left.setSpacing(8)
        self.square = ColorSquare()
        self.square.setMinimumSize(190, 120)
        self.hue = HueBar()
        left.addWidget(self.square)
        left.addWidget(self.hue)
        body.addLayout(left, 1)

        right = QVBoxLayout()
        right.setSpacing(6)
        hex_caption = QLabel("HEX")
        hex_caption.setObjectName("eyebrow")
        right.addWidget(hex_caption)
        self.hex_input = QLineEdit()
        self.hex_input.setMaxLength(7)
        self.hex_input.setPlaceholderText("#RRGGBB")
        right.addWidget(self.hex_input)
        right.addSpacing(4)
        presets_caption = QLabel("ГОТОВЫЕ ЦВЕТА")
        presets_caption.setObjectName("eyebrow")
        right.addWidget(presets_caption)
        grid = QGridLayout()
        grid.setSpacing(5)
        for index, hex_value in enumerate(PRESET_COLORS):
            swatch = QPushButton()
            swatch.setFixedSize(22, 22)
            swatch.setCursor(Qt.PointingHandCursor)
            swatch.setToolTip(hex_value)
            swatch.setStyleSheet(
                f"QPushButton {{ background:{hex_value}; border:1px solid rgba(255,255,255,0.16);"
                f" border-radius:6px; padding:0; }}"
                f"QPushButton:hover {{ border:2px solid #FFFFFF; }}")
            swatch.clicked.connect(
                lambda checked=False, v=hex_value: self.set_color(QColor(v), emit=True))
            grid.addWidget(swatch, index // 6, index % 6)
        right.addLayout(grid)
        right.addStretch()
        body.addLayout(right)
        root.addLayout(body)

        foot = QHBoxLayout()
        foot.addStretch()
        done = QPushButton("Готово")
        done.setObjectName("secondary")
        done.clicked.connect(self.finished.emit)
        foot.addWidget(done)
        root.addLayout(foot)

        self.square.changed.connect(self._from_square)
        self.hue.changed.connect(self._from_hue)
        self.hex_input.editingFinished.connect(self._from_hex)

    def _paint_badge(self, color):
        text = "#000000" if color.lightness() > 145 else "#FFFFFF"
        self.hex_badge.setText(color.name().upper())
        self.hex_badge.setStyleSheet(
            f"background:{color.name()}; border:1px solid {color.name()}; border-radius:10px; "
            f"padding:6px 11px; color:{text}; font-weight:700;")

    def set_color(self, color, emit=False):
        if not isinstance(color, QColor) or not color.isValid():
            return
        self._color = color
        h, _, _, _ = color.getHsvF()
        self.square.blockSignals(True)
        self.hue.blockSignals(True)
        self.square.set_color(color)
        self.hue.set_hue(0.0 if h < 0 else h)
        self.square.blockSignals(False)
        self.hue.blockSignals(False)
        self.hex_input.setText(color.name().upper())
        self._paint_badge(color)
        if emit:
            self.colorChanged.emit(color)

    def _sync(self):
        color = self.square.color()
        self._color = color
        self.hex_input.setText(color.name().upper())
        self._paint_badge(color)
        self.colorChanged.emit(color)

    def _from_square(self):
        self.hue.blockSignals(True)
        self.hue.set_hue(self.square._h)
        self.hue.blockSignals(False)
        self._sync()

    def _from_hue(self):
        self.square.blockSignals(True)
        self.square.set_hue(self.hue.hue())
        self.square.blockSignals(False)
        self._sync()

    def _from_hex(self):
        text = self.hex_input.text().strip()
        if not text:
            return
        if not text.startswith("#"):
            text = "#" + text
        color = QColor(text)
        if color.isValid():
            self.set_color(color)
            self.colorChanged.emit(color)

    def color(self):
        return self._color


class ThemePresetCard(QFrame):
    """Compact visual preview card for one-click theme presets."""

    selected = Signal(dict)

    def __init__(self, preset, active=False, parent=None):
        super().__init__(parent)
        self.preset = preset
        self.preset_id = preset["id"]
        self._active = bool(active)
        self.setObjectName("presetCard")
        self.setProperty("active", self._active)
        self.setCursor(Qt.PointingHandCursor)
        self.setMinimumHeight(104)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

        t = preset["theme"]
        accent = t["accent"]
        bg = t["background"]
        surface = t["surface"]
        border = t["border"]

        lay = QVBoxLayout(self)
        lay.setContentsMargins(12, 10, 12, 10)
        lay.setSpacing(7)

        # Mini wireframe preview of the ATLAS window in this palette
        preview = QFrame()
        preview.setFixedHeight(42)
        preview.setStyleSheet(
            f"QFrame {{ background: {bg}; border: 1px solid {border}; border-radius: 8px; }}"
        )
        pl = QHBoxLayout(preview)
        pl.setContentsMargins(0, 0, 0, 0)
        pl.setSpacing(0)

        mini_side = QFrame()
        mini_side.setFixedWidth(26)
        mini_side.setStyleSheet(
            f"background: {t['sidebar']}; border-right: 1px solid {border}; "
            f"border-top-left-radius: 7px; border-bottom-left-radius: 7px;"
        )
        msl = QVBoxLayout(mini_side)
        msl.setContentsMargins(5, 6, 5, 6)
        msl.setSpacing(4)
        d_top = QLabel()
        d_top.setFixedSize(14, 5)
        d_top.setStyleSheet(f"background: {accent}; border-radius: 2px; border: none;")
        msl.addWidget(d_top)
        for _ in range(2):
            ln = QLabel()
            ln.setFixedSize(14, 3)
            ln.setStyleSheet(f"background: {border}; border-radius: 1px; border: none;")
            msl.addWidget(ln)
        msl.addStretch()
        pl.addWidget(mini_side)

        mini_body = QVBoxLayout()
        mini_body.setContentsMargins(7, 7, 7, 7)
        mini_body.setSpacing(5)
        hero = QLabel()
        hero.setFixedHeight(10)
        hero.setStyleSheet(f"background: {surface}; border: 1px solid {border}; border-radius: 3px;")
        mini_body.addWidget(hero)
        row_cards = QHBoxLayout()
        row_cards.setSpacing(4)
        c1 = QLabel()
        c1.setFixedHeight(12)
        c1.setStyleSheet(f"background: {t['surface_alt']}; border: 1px solid {border}; border-radius: 3px;")
        c2 = QLabel()
        c2.setFixedSize(26, 12)
        c2.setStyleSheet(f"background: {accent}; border-radius: 3px; border: none;")
        row_cards.addWidget(c1, 1)
        row_cards.addWidget(c2)
        mini_body.addLayout(row_cards)
        pl.addLayout(mini_body, 1)
        lay.addWidget(preview)

        head = QHBoxLayout()
        head.setSpacing(4)
        name = QLabel(preset["name"])
        name.setObjectName("presetTitle")
        head.addWidget(name)
        head.addStretch()
        self.check = QLabel("●" if self._active else "")
        self.check.setObjectName("presetCheck")
        self.check.setStyleSheet(f"color: {accent}; font-size: 9pt;")
        head.addWidget(self.check)
        lay.addLayout(head)

        sub = QLabel(preset["subtitle"])
        sub.setObjectName("presetSub")
        lay.addWidget(sub)

    def set_active(self, active):
        self._active = bool(active)
        self.setProperty("active", self._active)
        self.check.setText("●" if self._active else "")
        self.style().unpolish(self)
        self.style().polish(self)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.selected.emit(self.preset)
        super().mousePressEvent(event)


class ColorRow(QFrame):
    """One theme colour: label, hex value and a clickable swatch."""

    activated = Signal(str)
    changed = Signal(str, str)

    def __init__(self, key, label, value, parent=None, auto_color=None):
        super().__init__(parent)
        self.key = key
        self.value = value
        self.auto_color = auto_color
        self.setObjectName("themeRow")
        lay = QHBoxLayout(self)
        lay.setContentsMargins(14, 8, 12, 8)
        lay.setSpacing(10)
        name = QLabel(label)
        name.setObjectName("rowLabel")
        lay.addWidget(name)
        lay.addStretch()
        self.hex_label = QLabel()
        self.hex_label.setObjectName("rowHex")
        lay.addWidget(self.hex_label)
        if auto_color is not None:
            self.auto_btn = QPushButton("АВТО")
            self.auto_btn.setObjectName("autoButton")
            self.auto_btn.setCursor(Qt.PointingHandCursor)
            self.auto_btn.setToolTip("Подбирать контрастный цвет автоматически")
            self.auto_btn.clicked.connect(self._set_auto)
            lay.addWidget(self.auto_btn)
        self.swatch = QPushButton()
        self.swatch.setObjectName("swatchButton")
        self.swatch.setFixedSize(40, 24)
        self.swatch.setCursor(Qt.PointingHandCursor)
        self.swatch.clicked.connect(lambda: self.activated.emit(self.key))
        lay.addWidget(self.swatch)
        self.set_value(value)

    def is_auto(self):
        return str(self.value).lower() == "auto" and self.auto_color is not None

    def resolved(self):
        if self.is_auto():
            return self.auto_color()
        return self.value

    def set_value(self, value):
        self.value = value
        shown = self.resolved()
        self.hex_label.setText("АВТО" if self.is_auto() else str(value).upper())
        self.swatch.setStyleSheet(
            f"QPushButton {{ background:{shown}; border:1px solid rgba(255,255,255,0.18);"
            f" border-radius:6px; padding:0; }}"
            f"QPushButton:hover {{ border:2px solid #FFFFFF; }}")

    def _set_auto(self):
        self.set_value("auto")
        self.changed.emit(self.key, "auto")

class LinkPanel(QFrame):
    """Inline Telegram linking panel — lives inside the notes dialog."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("linkPanel")
        self._code = ""
        self._url = ""

        lay = QVBoxLayout(self)
        lay.setContentsMargins(16, 14, 16, 14)
        lay.setSpacing(8)

        head = QHBoxLayout()
        title = QLabel("Привязка Telegram")
        title.setObjectName("rowLabel")
        head.addWidget(title)
        head.addStretch()
        close_btn = QPushButton("✕")
        close_btn.setObjectName("textButton")
        close_btn.setFixedWidth(34)
        close_btn.clicked.connect(self.hide)
        head.addWidget(close_btn)
        lay.addLayout(head)

        self.code_label = QLabel("")
        self.code_label.setObjectName("linkCode")
        self.code_label.setTextInteractionFlags(Qt.TextSelectableByMouse)
        lay.addWidget(self.code_label)

        self.url_label = QLabel("")
        self.url_label.setObjectName("linkUrl")
        self.url_label.setTextInteractionFlags(
            Qt.TextSelectableByMouse | Qt.TextBrowserInteraction)
        self.url_label.setOpenExternalLinks(True)
        lay.addWidget(self.url_label)

        self.status = QLabel("")
        self.status.setObjectName("hint")
        self.status.setWordWrap(True)
        lay.addWidget(self.status)

        row = QHBoxLayout()
        self.open_btn = QPushButton("Открыть бота  →")
        self.open_btn.setObjectName("secondary")
        self.open_btn.clicked.connect(self.open_bot)
        copy_btn = QPushButton("Скопировать код")
        copy_btn.setObjectName("textButton")
        copy_btn.clicked.connect(self.copy_code)
        row.addWidget(self.open_btn)
        row.addWidget(copy_btn)
        row.addStretch()
        lay.addLayout(row)

        self.hide()

    def show_link(self, code, url):
        self._code = code
        self._url = url
        self.code_label.setText(f"/atlas {code}")
        self.url_label.setText(f'<a href="{url}">{url}</a>')
        self.status.setText("Ждём подтверждения в боте…")
        self.show()

    def set_status(self, text):
        self.status.setText(text)

    def open_bot(self):
        try:
            opened = webbrowser.open(self._url)
        except Exception:
            opened = False
        if not opened:
            self.set_status("Браузер не открылся — скопируйте код и отправьте боту вручную.")

    def copy_code(self):
        QApplication.clipboard().setText(f"/atlas {self._code}")
        self.set_status("Команда скопирована в буфер обмена.")


class NotesDialog(AnimatedDialog):
    def __init__(self, config, parent=None):
        super().__init__(parent)
        self.config = config
        self.notes = load_notes()
        self.current_id = None
        self._pending_code = None
        self._poll = QTimer(self)
        self._poll.setInterval(3000)
        self._poll.timeout.connect(self._poll_link)

        self.setWindowTitle("ATLAS · Заметки")
        self.setMinimumSize(820, 620)
        self.setModal(False)

        root = QVBoxLayout(self)
        root.setContentsMargins(26, 24, 26, 24)
        root.setSpacing(14)

        head = QHBoxLayout()
        title = QLabel("Заметки")
        title.setObjectName("heading")
        head.addWidget(title)
        head.addStretch()
        self.tg_label = QLabel()
        self.tg_label.setObjectName("pill")
        head.addWidget(self.tg_label)
        self.tg_btn = QPushButton("Привязать Telegram")
        self.tg_btn.setObjectName("secondary")
        self.tg_btn.clicked.connect(self.link_telegram)
        head.addWidget(self.tg_btn)
        root.addLayout(head)

        self.link_panel = LinkPanel()
        root.addWidget(self.link_panel)

        body = QHBoxLayout()
        body.setSpacing(14)

        left = QVBoxLayout()
        left.setSpacing(8)
        self.list = QListWidget()
        self.list.setSpacing(4)
        self.list.currentItemChanged.connect(self._select_note)
        left.addWidget(self.list, 1)
        add_btn = QPushButton("＋ Новая заметка")
        add_btn.setObjectName("secondary")
        add_btn.clicked.connect(self.new_note)
        left.addWidget(add_btn)
        body.addLayout(left, 1)

        right = QVBoxLayout()
        right.setSpacing(10)
        self.text_edit = QTextEdit()
        self.text_edit.setPlaceholderText("Текст заметки…")
        right.addWidget(self.text_edit, 1)

        due_row = QHBoxLayout()
        due_row.addWidget(QLabel("Напомнить"))
        self.due_edit = QDateTimeEdit()
        self.due_edit.setCalendarPopup(True)
        self.due_edit.setDisplayFormat("dd.MM.yyyy  HH:mm")
        self.due_edit.setDateTime(QDateTime.currentDateTime().addSecs(3600))
        due_row.addWidget(self.due_edit, 1)
        right.addLayout(due_row)

        toggle_row = QHBoxLayout()
        toggle_row.addWidget(QLabel("Отправить в Telegram"))
        toggle_row.addStretch()
        self.notify_switch = ToggleSwitch(False)
        toggle_row.addWidget(self.notify_switch)
        right.addLayout(toggle_row)

        self.hint = QLabel("Выключено — заметка останется только в ATLAS. "
                           "Включено — в указанное время бот пришлёт напоминание.")
        self.hint.setObjectName("hint")
        self.hint.setWordWrap(True)
        right.addWidget(self.hint)

        actions = QHBoxLayout()
        save_btn = QPushButton("Сохранить")
        save_btn.setObjectName("primary")
        save_btn.clicked.connect(self.save_note)
        delete_btn = QPushButton("Удалить")
        delete_btn.setObjectName("textButton")
        delete_btn.clicked.connect(self.delete_note)
        actions.addWidget(save_btn)
        actions.addWidget(delete_btn)
        actions.addStretch()
        right.addLayout(actions)
        body.addLayout(right, 2)

        root.addLayout(body, 1)
        self.refresh_list()
        self._update_tg_label()

    # -- telegram ------------------------------------------------------

    
    def _update_tg_label(self):
        tg = self.config.get("telegram") or {}
        if tg.get("chat_id"):
            name = tg.get("username")
            self.tg_label.setText(f"@{name}" if name else f"id {tg['chat_id']}")
            self.tg_btn.setText("Отвязать")
        else:
            self.tg_label.setText("Telegram не привязан")
            self.tg_btn.setText("Привязать Telegram")

    def link_telegram(self):
        tg = self.config.setdefault("telegram", {})
        if tg.get("chat_id"):
            tg["chat_id"] = None
            tg["username"] = None
            save_config(self.config)
            self._update_tg_label()
            self.link_panel.hide()
            return

        code = "".join(random.choices("ABCDEFGHJKLMNPQRSTUVWXYZ23456789", k=8))
        url = f"https://t.me/{ATLAS_BOT}?start={code}"
        self.link_panel.show_link(code, url)

        try:
            atlas_api(self.config, "/api/atlas/link/start", {"code": code})
        except Exception as exc:
            self.link_panel.set_status(f"Сервер недоступен: {exc}")
            return

        try:
            opened = webbrowser.open(url)
        except Exception:
            opened = False
        if not opened:
            self.link_panel.set_status(
                "Браузер не открылся — скопируйте код и отправьте боту вручную.")

        self._pending_code = code
        self._poll.start()

    def _poll_link(self):
        code = self._pending_code
        if not code:
            self._poll.stop()
            return
        try:
            data = atlas_api(self.config, f"/api/atlas/link/status?code={code}")
        except Exception:
            return
        if data.get("linked"):
            self._poll.stop()
            self._pending_code = None
            tg = self.config.setdefault("telegram", {})
            tg["chat_id"] = data.get("chat_id")
            tg["username"] = data.get("username")
            save_config(self.config)
            self._update_tg_label()
            self.link_panel.set_status("✅ Telegram привязан.")
            QTimer.singleShot(2500, self.link_panel.hide)

    # -- notes ---------------------------------------------------------
    def refresh_list(self):
        self.list.blockSignals(True)
        self.list.clear()
        for note in sorted(self.notes, key=lambda n: n.get("created", 0), reverse=True):
            preview = (note.get("text") or "").strip().splitlines()
            label = preview[0][:48] if preview else "Пустая заметка"
            mark = "🔔 " if note.get("notify") else ""
            item = QListWidgetItem(f"{mark}{label}")
            item.setData(Qt.UserRole, note.get("id"))
            self.list.addItem(item)
        self.list.blockSignals(False)

    def _select_note(self, current, previous):
        if current is None:
            return
        note_id = current.data(Qt.UserRole)
        note = next((n for n in self.notes if n.get("id") == note_id), None)
        if note is None:
            return
        self.current_id = note_id
        self.text_edit.setPlainText(note.get("text", ""))
        self.notify_switch.setChecked(bool(note.get("notify")))
        due = note.get("due")
        if due:
            self.due_edit.setDateTime(QDateTime.fromSecsSinceEpoch(int(due)))
        else:
            self.due_edit.setDateTime(QDateTime.currentDateTime().addSecs(3600))
        self.hint.setText("Выключено — заметка останется только в ATLAS. "
                          "Включено — в указанное время бот пришлёт напоминание.")

    def new_note(self):
        self.current_id = None
        self.list.clearSelection()
        self.text_edit.clear()
        self.notify_switch.setChecked(False)
        self.due_edit.setDateTime(QDateTime.currentDateTime().addSecs(3600))
        self.text_edit.setFocus()

    def save_note(self):
        text = self.text_edit.toPlainText().strip()
        if not text:
            self.hint.setText("⚠️ Заметка пустая — напишите текст.")
            return
        notify = self.notify_switch.isChecked()
        due = self.due_edit.dateTime().toSecsSinceEpoch()
        if self.current_id:
            disk_notes = load_notes()
            disk_note = next((n for n in disk_notes if n.get("id") == self.current_id), None)
            note = next((n for n in self.notes if n.get("id") == self.current_id), None)
            if note is None:
                return
            # Reset `sent` only when schedule or notification flag changed
            keep_sent = bool(disk_note.get("sent")) if (
                disk_note is not None
                and disk_note.get("due") == due
                and bool(disk_note.get("notify")) == bool(notify)
            ) else False
            note.update({"text": text, "notify": notify, "due": due, "sent": keep_sent})
        else:
            self.notes.append({
                "id": uuid.uuid4().hex,
                "text": text,
                "created": datetime.now().timestamp(),
                "due": due,
                "notify": notify,
                "sent": False,
            })
        save_notes(self.notes)
        self.refresh_list()
        self.hint.setText("✅ Заметка сохранена.")

    def delete_note(self):
        if not self.current_id:
            self.hint.setText("⚠️ Сначала выберите заметку в списке.")
            return
        self.notes = [n for n in self.notes if n.get("id") != self.current_id]
        save_notes(self.notes)
        self.current_id = None
        self.text_edit.clear()
        self.refresh_list()
        self.hint.setText("Заметка удалена.")

class Dashboard(AnimatedDialog):
    configChanged = Signal(dict)
    sectionRequested = Signal(str)
    themePreview = Signal(dict)
    updateRequested = Signal()

    def __init__(self, config, parent=None):
        super().__init__(parent)
        self.config = json.loads(json.dumps(config))
        self.theme = theme_of(self.config)
        self._original_theme = dict(self.theme)
        self._saved = False
        self._dirty = False
        self._reset_armed = False
        self._columns = 3
        self._cards = []
        self._active_key = None
        self._nav_meta = []
        self._compact_state = None
        self._cards_signature = None
        self._last_total = None
        self._page_anim = None
        self._pending_code = None

        self._poll = QTimer(self)
        self._poll.setInterval(3000)
        self._poll.timeout.connect(self._poll_link)

        self._layout_timer = QTimer(self)
        self._layout_timer.setSingleShot(True)
        self._layout_timer.setInterval(30)
        self._layout_timer.timeout.connect(self._relayout)

        self.setWindowTitle("ATLAS · Панель управления")
        self.setWindowFlags(self.windowFlags()
                            | Qt.WindowMinimizeButtonHint
                            | Qt.WindowMaximizeButtonHint)
        self.setMinimumSize(680, 480)
        self.resize(1200, 790)

        shell = QHBoxLayout(self)
        shell.setContentsMargins(0, 0, 0, 0)
        shell.setSpacing(0)

        # ---------------- Left navigation rail ----------------
        self.sidebar = QFrame()
        self.sidebar.setObjectName("sidebar")
        self.sidebar.setFixedWidth(int(self.theme.get("sidebar_width", 228)))
        side = QVBoxLayout(self.sidebar)
        side.setContentsMargins(18, 24, 18, 18)
        side.setSpacing(8)

        brand_row = QHBoxLayout()
        brand_row.setSpacing(10)
        self.brand_icon = VectorIcon("brand", size=26, stroke=2.0)
        brand_row.addWidget(self.brand_icon, 0, Qt.AlignVCenter)
        self.brand_label = QLabel("ATLAS")
        self.brand_label.setObjectName("brand")
        brand_row.addWidget(self.brand_label, 0, Qt.AlignVCenter)
        brand_row.addStretch()
        side.addLayout(brand_row)
        self.subbrand_label = QLabel("DESKTOP WORKSPACE")
        self.subbrand_label.setObjectName("eyebrow")
        side.addWidget(self.subbrand_label)
        side.addSpacing(26)
        self.nav_caption = QLabel("РАЗДЕЛЫ")
        self.nav_caption.setObjectName("eyebrow")
        side.addWidget(self.nav_caption)

        self.nav_buttons = []
        self.pages = QStackedWidget()
        self.pages.setObjectName("contentStack")

        # ================= Overview page =================
        general = QWidget()
        gl = QVBoxLayout(general)
        gl.setContentsMargins(2, 6, 2, 6)
        gl.setSpacing(16)

        balance = QFrame()
        balance.setObjectName("balanceCard")
        bl = QHBoxLayout(balance)
        bl.setContentsMargins(24, 20, 24, 20)
        bl.setSpacing(26)
        left = QVBoxLayout()
        left.setSpacing(3)
        b_kicker = QLabel("ХРАНИЛИЩЕ ATLAS")
        b_kicker.setObjectName("eyebrow")
        self.balance_value = QLabel("0 Б")
        self.balance_value.setObjectName("balanceValue")
        b_caption = QLabel("занято на полке")
        b_caption.setObjectName("muted")
        left.addWidget(b_kicker)
        left.addWidget(self.balance_value)
        left.addWidget(b_caption)
        bl.addLayout(left)

        self.stats_widget = QWidget()
        stats_row = QHBoxLayout(self.stats_widget)
        stats_row.setContentsMargins(0, 0, 0, 0)
        stats_row.setSpacing(26)
        divider = QFrame()
        divider.setObjectName("vDivider")
        divider.setFixedWidth(1)
        stats_row.addWidget(divider)
        stats = QHBoxLayout()
        stats.setSpacing(34)
        self.stat_files = self._stat_column(stats, "ФАЙЛОВ")
        self.stat_sections = self._stat_column(stats, "РАЗДЕЛОВ")
        self.stat_hotkey = self._stat_column(stats, "ГОРЯЧАЯ КЛАВИША")
        stats_row.addLayout(stats)
        bl.addWidget(self.stats_widget)
        bl.addStretch()
        gl.addWidget(balance)

        grid_head = QHBoxLayout()
        grid_title = QLabel("Быстрый доступ")
        grid_title.setObjectName("sectionTitle")
        grid_head.addWidget(grid_title)
        grid_head.addStretch()
        grid_hint = QLabel("нажмите на карточку, чтобы открыть раздел")
        grid_hint.setObjectName("hint")
        grid_head.addWidget(grid_hint)
        gl.addLayout(grid_head)

        self.cards_grid = QGridLayout()
        self.cards_grid.setSpacing(14)
        self.cards_grid.setContentsMargins(0, 0, 0, 0)
        for col in range(4):
            self.cards_grid.setColumnStretch(col, 1)
        gl.addLayout(self.cards_grid)

        summary = QFrame()
        summary.setObjectName("surfaceCard")
        sm = QVBoxLayout(summary)
        sm.setContentsMargins(20, 18, 20, 18)
        sm.setSpacing(10)
        summary_title = QLabel("Текущая конфигурация")
        summary_title.setObjectName("sectionTitle")
        sm.addWidget(summary_title)
        self.summary_hotkey = self._summary_row(sm, "Горячая клавиша")
        self.summary_telegram = self._summary_row(sm, "Telegram")
        self.summary_accent = self._summary_row(sm, "Акцент")
        open_settings = QPushButton("Открыть настройки  →")
        open_settings.setObjectName("secondary")
        open_settings.clicked.connect(lambda: self.select_page(2))
        sm.addWidget(open_settings, 0, Qt.AlignLeft)
        gl.addWidget(summary)
        gl.addStretch()

        # ================= Settings page =================
        settings_page = QWidget()
        stl = QVBoxLayout(settings_page)
        stl.setContentsMargins(2, 6, 2, 6)
        stl.setSpacing(12)

        scroll = QScrollArea()
        scroll.setObjectName("themeScroll")
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        inner = QWidget()
        il = QVBoxLayout(inner)
        il.setContentsMargins(0, 0, 8, 0)
        il.setSpacing(14)

        # --- Telegram ---
        tg_card = QFrame()
        tg_card.setObjectName("surfaceCard")
        tg = QVBoxLayout(tg_card)
        tg.setContentsMargins(20, 18, 20, 18)
        tg.setSpacing(10)
        tg_head = QHBoxLayout()
        tg_title = QLabel("Telegram")
        tg_title.setObjectName("sectionTitle")
        tg_head.addWidget(tg_title)
        tg_head.addStretch()
        self.tg_label = QLabel()
        self.tg_label.setObjectName("pill")
        tg_head.addWidget(self.tg_label)
        self.tg_btn = QPushButton("Привязать Telegram")
        self.tg_btn.setObjectName("secondary")
        self.tg_btn.clicked.connect(self.link_telegram)
        tg_head.addWidget(self.tg_btn)
        tg.addLayout(tg_head)
        tg_desc = QLabel("Привяжите аккаунт, чтобы получать напоминания из заметок в боте.")
        tg_desc.setObjectName("muted")
        tg_desc.setWordWrap(True)
        tg.addWidget(tg_desc)
        self.link_panel = LinkPanel()
        tg.addWidget(self.link_panel)
        il.addWidget(tg_card)
        update_card = QFrame()
        update_card.setObjectName("surfaceCard")
        uc = QHBoxLayout(update_card)
        uc.setContentsMargins(20, 16, 20, 16)
        uc.setSpacing(12)
        update_label = QLabel(f"Версия ATLAS {__version__}")
        update_label.setObjectName("muted")
        uc.addWidget(update_label)
        uc.addStretch()
        check_btn = QPushButton("Проверить обновления")
        check_btn.setObjectName("secondary")
        check_btn.clicked.connect(self.updateRequested.emit)
        uc.addWidget(check_btn)
        il.addWidget(update_card)

        # --- Hotkey ---
        hotkey_card = QFrame()
        hotkey_card.setObjectName("surfaceCard")
        hc = QVBoxLayout(hotkey_card)
        hc.setContentsMargins(20, 18, 20, 18)
        hc.setSpacing(10)
        hk_title = QLabel("Горячая клавиша")
        hk_title.setObjectName("sectionTitle")
        hk_desc = QLabel("Комбинация для вызова кругового меню ATLAS.")
        hk_desc.setObjectName("muted")
        self.hotkey = HotkeyCapture(self.config.get("hotkey", "ctrl+space"))
        self.hotkey.setObjectName("hotkeyInput")
        self.hotkey.textChanged.connect(self._mark_dirty)
        hk_hint = QLabel("Нажмите на поле — старый бинд очистится. "
                         "Удерживайте Ctrl, Alt, Shift или Win и нажмите новую клавишу.")
        hk_hint.setObjectName("hint")
        hk_hint.setWordWrap(True)
        hc.addWidget(hk_title)
        hc.addWidget(hk_desc)
        hc.addWidget(self.hotkey)
        hc.addWidget(hk_hint)
        il.addWidget(hotkey_card)

        # --- Theme Presets ---
        presets_card = QFrame()
        presets_card.setObjectName("surfaceCard")
        pc = QVBoxLayout(presets_card)
        pc.setContentsMargins(20, 18, 20, 18)
        pc.setSpacing(12)
        presets_head = QHBoxLayout()
        presets_title = QLabel("Пресеты тем")
        presets_title.setObjectName("sectionTitle")
        presets_head.addWidget(presets_title)
        presets_head.addStretch()
        self.preset_badge = QLabel("Своя тема")
        self.preset_badge.setObjectName("pill")
        presets_head.addWidget(self.preset_badge)
        pc.addLayout(presets_head)
        presets_desc = QLabel("Готовые гармоничные палитры — нажмите на карточку, чтобы примерить сразу. Любой цвет ниже можно подстроить вручную.")
        presets_desc.setObjectName("muted")
        presets_desc.setWordWrap(True)
        pc.addWidget(presets_desc)

        presets_grid = QGridLayout()
        presets_grid.setSpacing(10)
        self.preset_cards = {}
        for idx, preset in enumerate(THEME_PRESETS):
            card = ThemePresetCard(preset, active=False)
            card.selected.connect(self._apply_preset)
            presets_grid.addWidget(card, idx // 4, idx % 4)
            self.preset_cards[preset["id"]] = card
        for col in range(4):
            presets_grid.setColumnStretch(col, 1)
        pc.addLayout(presets_grid)
        il.addWidget(presets_card)

        # --- Colours ---
        colors_card = QFrame()
        colors_card.setObjectName("surfaceCard")
        cc = QVBoxLayout(colors_card)
        cc.setContentsMargins(20, 18, 20, 18)
        cc.setSpacing(8)
        colors_title = QLabel("Цвета")
        colors_title.setObjectName("sectionTitle")
        colors_desc = QLabel("Нажмите на образец, чтобы открыть палитру.")
        colors_desc.setObjectName("muted")
        colors_desc.setWordWrap(True)
        cc.addWidget(colors_title)
        cc.addWidget(colors_desc)

        self.color_rows = {}
        self.colors_layout = cc
        for key, label in COLOR_FIELDS:
            auto = None
            if key == "button_text":
                auto = lambda: _contrast_text(_safe_color(self.theme.get("accent")))
            row = ColorRow(key, label, self.theme.get(key, DEFAULT_THEME[key]), auto_color=auto)
            row.activated.connect(self._open_picker)
            row.changed.connect(self._on_color_changed)
            cc.addWidget(row)
            self.color_rows[key] = row

        self.picker = InlineColorPicker()
        self.picker.hide()
        self.picker.colorChanged.connect(self._on_picker_color)
        self.picker.finished.connect(self._close_picker)
        il.addWidget(colors_card)
        self._sync_preset_highlight()

        # --- Sizes ---
        size_card = QFrame()
        size_card.setObjectName("surfaceCard")
        szc = QVBoxLayout(size_card)
        szc.setContentsMargins(20, 18, 20, 18)
        szc.setSpacing(10)
        size_title = QLabel("Размеры")
        size_title.setObjectName("sectionTitle")
        szc.addWidget(size_title)
        size_row = QHBoxLayout()
        size_row.setSpacing(12)
        size_row.addWidget(QLabel("Скругление"))
        self.radius_spin = QSpinBox()
        self.radius_spin.setRange(0, 28)
        self.radius_spin.setValue(int(self.theme.get("radius", 14)))
        self.radius_spin.valueChanged.connect(self._on_size_changed)
        size_row.addWidget(self.radius_spin)
        size_row.addWidget(QLabel("Панель"))
        self.sidebar_spin = QSpinBox()
        self.sidebar_spin.setRange(180, 340)
        self.sidebar_spin.setValue(int(self.theme.get("sidebar_width", 228)))
        self.sidebar_spin.valueChanged.connect(self._on_size_changed)
        size_row.addWidget(self.sidebar_spin)
        size_row.addWidget(QLabel("Карточка"))
        self.card_spin = QSpinBox()
        self.card_spin.setRange(100, 240)
        self.card_spin.setValue(int(self.theme.get("card_height", 136)))
        self.card_spin.valueChanged.connect(self._on_size_changed)
        size_row.addWidget(self.card_spin)
        size_row.addStretch()
        szc.addLayout(size_row)
        il.addWidget(size_card)

        # --- Radial menu items ---
        menu_card = QFrame()
        menu_card.setObjectName("surfaceCard")
        mc = QVBoxLayout(menu_card)
        mc.setContentsMargins(20, 18, 20, 18)
        mc.setSpacing(10)
        menu_title = QLabel("Круговое меню")
        menu_title.setObjectName("sectionTitle")
        menu_desc = QLabel("Меняйте порядок разделов, включайте и отключайте их.")
        menu_desc.setObjectName("muted")
        self.items_list = QListWidget()
        self.items_list.setObjectName("itemList")
        self.items_list.setDragDropMode(QListWidget.InternalMove)
        self.items_list.itemChanged.connect(self._mark_dirty)
        self.items_list.model().rowsMoved.connect(self._mark_dirty)
        mc.addWidget(menu_title)
        mc.addWidget(menu_desc)
        mc.addWidget(self.items_list, 1)
        self.populate_items()
        add_row = QHBoxLayout()
        self.new_name = QLineEdit()
        self.new_name.setPlaceholderText("Название нового раздела")
        self.new_kind = QComboBox()
        self.new_kind.addItem("Заметки", "notes")
        self.new_kind.addItem("Конвертации", "converter")
        self.new_kind.addItem("Хранилище", "storage")
        self.new_kind.addItem("Дашборд", "dashboard")
        add = QPushButton("＋ Добавить")
        add.setObjectName("secondary")
        add.clicked.connect(self.add_item)
        remove = QPushButton("Удалить выбранное")
        remove.setObjectName("textButton")
        remove.clicked.connect(self.remove_item)
        add_row.addWidget(self.new_name, 1)
        add_row.addWidget(self.new_kind)
        add_row.addWidget(add)
        mc.addLayout(add_row)
        mc.addWidget(remove, 0, Qt.AlignLeft)
        il.addWidget(menu_card)

        # --- Reset ---
        reset_row = QHBoxLayout()
        self.reset_btn = QPushButton("Сбросить всё")
        self.reset_btn.setObjectName("textButton")
        self.reset_btn.clicked.connect(self.reset_all)
        reset_row.addWidget(self.reset_btn)
        reset_row.addStretch()
        il.addLayout(reset_row)
        il.addStretch()

        scroll.setWidget(inner)
        stl.addWidget(scroll, 1)

        # ================= Storage page =================
        storage_page = QWidget()
        sl = QVBoxLayout(storage_page)
        sl.setContentsMargins(2, 6, 2, 6)
        sl.setSpacing(14)

        storage_card = QFrame()
        storage_card.setObjectName("surfaceCard")
        sc = QVBoxLayout(storage_card)
        sc.setContentsMargins(20, 18, 20, 18)
        sc.setSpacing(12)
        storage_title = QLabel("Хранилище ATLAS")
        storage_title.setObjectName("sectionTitle")
        storage_desc = QLabel("Файлы, добавленные в ATLAS, копируются в отдельную папку. "
                              "Исходники остаются на месте.")
        storage_desc.setObjectName("muted")
        storage_desc.setWordWrap(True)
        path_label = QLabel(str(STORAGE_DIR))
        path_label.setObjectName("pathBox")
        path_label.setTextInteractionFlags(Qt.TextSelectableByMouse)
        path_label.setWordWrap(True)
        open_btn = QPushButton("Открыть папку  →")
        open_btn.setObjectName("secondary")
        open_btn.clicked.connect(lambda: os.startfile(str(STORAGE_DIR)))
        sc.addWidget(storage_title)
        sc.addWidget(storage_desc)
        sc.addWidget(path_label)
        sc.addWidget(open_btn, 0, Qt.AlignLeft)
        sl.addWidget(storage_card)

        list_card = QFrame()
        list_card.setObjectName("surfaceCard")
        lc = QVBoxLayout(list_card)
        lc.setContentsMargins(20, 18, 20, 18)
        lc.setSpacing(10)
        list_head = QHBoxLayout()
        list_title = QLabel("Содержимое полки")
        list_title.setObjectName("sectionTitle")
        list_head.addWidget(list_title)
        list_head.addStretch()
        self.storage_count = QLabel("0 объектов")
        self.storage_count.setObjectName("pill")
        list_head.addWidget(self.storage_count)
        lc.addLayout(list_head)
        self.storage_list = QListWidget()
        lc.addWidget(self.storage_list, 1)
        sl.addWidget(list_card, 1)

        pages = [("Обзор", "home", general),
                 ("Хранилище", "storage", storage_page),
                 ("Настройки", "settings", settings_page)]
        for index, (label, icon_kind, page) in enumerate(pages):
            button = QPushButton(f"  {label}")
            button.setObjectName("navButton")
            button.setIconSize(QSize(18, 18))
            button.setCheckable(True)
            button.clicked.connect(lambda checked=False, i=index: self.select_page(i))
            side.addWidget(button)
            self.nav_buttons.append(button)
            self._nav_meta.append((icon_kind, label))
            self.pages.addWidget(page)
        self._refresh_nav_icons()


        side.addStretch()
        self.side_status = QLabel("●  ATLAS АКТИВЕН")
        self.side_status.setObjectName("sidebarStatus")
        side.addWidget(self.side_status)
        self.side_version = QLabel("DESKTOP · WINDOWS")
        self.side_version.setObjectName("eyebrow")
        side.addWidget(self.side_version)
        shell.addWidget(self.sidebar)

        # ---------------- Main content ----------------
        content = AmbientCanvas()
        cr = QVBoxLayout(content)
        cr.setContentsMargins(26, 0, 26, 20)
        cr.setSpacing(14)

        cr.addWidget(GarlandWidget())

        top = QHBoxLayout()
        self.breadcrumb = QLabel("ATLAS  /  ПАНЕЛЬ УПРАВЛЕНИЯ")
        self.breadcrumb.setObjectName("eyebrow")
        top.addWidget(self.breadcrumb)
        top.addStretch()
        self.clock_label = QLabel(datetime.now().strftime("%d.%m.%Y  ·  %H:%M"))
        self.clock_label.setObjectName("muted")
        top.addWidget(self.clock_label)
        self.status_pill = QLabel("●  СИСТЕМА АКТИВНА")
        self.status_pill.setObjectName("statusPill")
        top.addWidget(self.status_pill)
        cr.addLayout(top)

        cr.addWidget(self.pages, 1)

        self.footer = QWidget()
        footer = QHBoxLayout(self.footer)
        footer.setContentsMargins(0, 0, 0, 0)
        self.footer_note = QLabel("Все изменения применятся после сохранения.")
        self.footer_note.setObjectName("muted")
        footer.addWidget(self.footer_note)
        footer.addStretch()
        self.save_btn = QPushButton("Сохранить изменения  →")
        self.save_btn.setObjectName("primary")
        self.save_btn.clicked.connect(self.save)
        footer.addWidget(self.save_btn)
        self.footer.setVisible(False)
        cr.addWidget(self.footer)

        shell.addWidget(content, 1)

        self.toast = Toast(self)
        self.select_page(0)
        self.refresh_data()
        self._relayout()

    # ------------------------------------------------------------------
    def _stat_column(self, layout, caption):
        col = QVBoxLayout()
        col.setSpacing(2)
        cap = QLabel(caption)
        cap.setObjectName("eyebrow")
        val = QLabel("—")
        val.setObjectName("statValue")
        col.addWidget(cap)
        col.addWidget(val)
        layout.addLayout(col)
        return val

    def _summary_row(self, layout, caption):
        row = QHBoxLayout()
        cap = QLabel(caption)
        cap.setObjectName("muted")
        val = QLabel("—")
        val.setObjectName("rowLabel")
        row.addWidget(cap)
        row.addStretch()
        row.addWidget(val)
        layout.addLayout(row)
        return val

    # ------------------------------------------------------------------
    def _mark_dirty(self, *_):
        if self._dirty:
            return
        self._dirty = True
        self.footer.setVisible(True)

    def _clear_dirty(self):
        self._dirty = False
        self.footer.setVisible(False)
        self.footer_note.setText("Все изменения применятся после сохранения.")

    # ------------------------------------------------------------------
    def _update_tg_label(self):
        tg = self.config.get("telegram") or {}
        if tg.get("chat_id"):
            name = tg.get("username")
            self.tg_label.setText(f"@{name}" if name else f"id {tg['chat_id']}")
            self.tg_btn.setText("Отвязать")
            self.summary_telegram.setText(f"@{name}" if name else f"id {tg['chat_id']}")
        else:
            self.tg_label.setText("Не привязан")
            self.tg_btn.setText("Привязать Telegram")
            self.summary_telegram.setText("не привязан")

    def link_telegram(self):
        tg = self.config.setdefault("telegram", {})
        if tg.get("chat_id"):
            tg["chat_id"] = None
            tg["username"] = None
            self._update_tg_label()
            self.link_panel.hide()
            self._mark_dirty()
            return

        code = "".join(random.choices("ABCDEFGHJKLMNPQRSTUVWXYZ23456789", k=8))
        url = f"https://t.me/{ATLAS_BOT}?start={code}"
        self.link_panel.show_link(code, url)

        try:
            atlas_api(self.config, "/api/atlas/link/start", {"code": code})
        except Exception as exc:
            self.link_panel.set_status(f"Сервер недоступен: {exc}")
            return

        try:
            opened = webbrowser.open(url)
        except Exception:
            opened = False
        if not opened:
            self.link_panel.set_status(
                "Браузер не открылся — скопируйте код и отправьте боту вручную.")

        self._pending_code = code
        self._poll.start()

    def _poll_link(self):
        code = self._pending_code
        if not code:
            self._poll.stop()
            return
        try:
            data = atlas_api(self.config, f"/api/atlas/link/status?code={code}")
        except Exception:
            return
        if data.get("linked"):
            self._poll.stop()
            self._pending_code = None
            tg = self.config.setdefault("telegram", {})
            tg["chat_id"] = data.get("chat_id")
            tg["username"] = data.get("username")
            self._update_tg_label()
            self.link_panel.set_status("✅ Telegram привязан.")
            QTimer.singleShot(2500, self.link_panel.hide)
            self._mark_dirty()

    # ------------------------------------------------------------------
    def _card_value(self, kind):
        if kind == "converter":
            return "Документы · Фото · Медиа"
        if kind == "storage":
            count, total = storage_stats()
            return f"{count} файлов · {human_size(total)}"
        if kind == "notes":
            notes = load_notes()
            pending = sum(1 for n in notes if n.get("notify") and not n.get("sent"))
            return f"{len(notes)} заметок · {pending} с напоминанием"
        if kind == "dashboard":
            return "Тема · Горячая клавиша"
        return "Раздел ATLAS"

    def refresh_cards(self):
        signature = (json.dumps(self.config.get("items", []), sort_keys=True, ensure_ascii=False),
                     int(self.theme.get("card_height", 136)))
        if signature == self._cards_signature and self._cards:
            return
        self._cards_signature = signature
        while self.cards_grid.count():
            item = self.cards_grid.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()
        items = self.config.get("items", [])
        height = int(self.theme.get("card_height", 136))
        self._cards = []
        for item in items:
            card = SectionCard(item, self._card_value(item.get("kind", "")), height)
            card.activated.connect(self.sectionRequested.emit)
            self._cards.append(card)
        self._reflow_cards(getattr(self, "_columns", 3))
        self._animate_cards_in()

    def _animate_cards_in(self):
        for index, card in enumerate(self._cards):
            effect = QGraphicsOpacityEffect(card)
            card.setGraphicsEffect(effect)
            anim = QPropertyAnimation(effect, b"opacity", card)
            anim.setDuration(240)
            anim.setStartValue(0.0)
            anim.setEndValue(1.0)
            anim.setEasingCurve(QEasingCurve.OutCubic)
            anim.finished.connect(lambda c=card: self._clear_effect(c))
            QTimer.singleShot(index * 50, lambda a=anim: self._safe_start(a))

    @staticmethod
    def _clear_effect(widget):
        try:
            widget.setGraphicsEffect(None)
        except RuntimeError:
            pass

    @staticmethod
    def _safe_start(anim):
        try:
            anim.start()
        except RuntimeError:
            pass

    def _reflow_cards(self, columns):
        columns = max(1, min(4, int(columns)))
        self._columns = columns
        while self.cards_grid.count():
            self.cards_grid.takeAt(0)
        for index, widget in enumerate(getattr(self, "_cards", [])):
            self.cards_grid.addWidget(widget, index // columns, index % columns)

        height = int(self.theme.get("card_height", 136))
        rows = (len(getattr(self, "_cards", [])) + columns - 1) // columns
        for row in range(rows):
            self.cards_grid.setRowMinimumHeight(row, height)
        for col in range(4):
            self.cards_grid.setColumnStretch(col, 1 if col < columns else 0)

        self.cards_grid.invalidate()
        self.cards_grid.activate()

    def _relayout(self):
        if not hasattr(self, "stats_widget"):
            return
        width = self.width()
        compact = width < 940
        side_width = 76 if compact else int(self.theme.get("sidebar_width", 228))
        self.sidebar.setFixedWidth(side_width)
        if compact != self._compact_state:
            self._compact_state = compact
            if compact:
                self.brand_label.hide()
                self.subbrand_label.hide()
                self.nav_caption.hide()
                self.side_status.hide()
                self.side_version.hide()
                for index, button in enumerate(self.nav_buttons):
                    _, label = self._nav_meta[index]
                    button.setText("")
                    button.setToolTip(label)
            else:
                self.brand_label.show()
                self.subbrand_label.show()
                self.nav_caption.show()
                self.side_status.show()
                self.side_version.show()
                for index, button in enumerate(self.nav_buttons):
                    _, label = self._nav_meta[index]
                    button.setText(f"  {label}")
                    button.setToolTip("")

        self.stats_widget.setVisible(width >= 880)
        self.breadcrumb.setVisible(width >= 760)
        self.status_pill.setVisible(width >= 700)

        available = max(240, width - side_width - 90)
        columns = max(1, min(4, available // 250))
        if columns != getattr(self, "_columns", 0):
            self._reflow_cards(columns)

    def refresh_storage_page(self):
        self.storage_list.clear()
        files = sorted([p for p in STORAGE_DIR.iterdir() if p.is_file()],
                       key=lambda p: p.stat().st_mtime, reverse=True)
        for path in files:
            try:
                size = human_size(path.stat().st_size)
                stamp = datetime.fromtimestamp(path.stat().st_mtime).strftime("%d.%m.%Y %H:%M")
            except OSError:
                size, stamp = "—", "—"
            item = QListWidgetItem(f"  ◈   {path.name}\n       {size}  ·  {stamp}")
            item.setData(Qt.UserRole, str(path))
            item.setSizeHint(QSize(100, 57))
            self.storage_list.addItem(item)
        self.storage_count.setText(f"{len(files)} объектов")

    def refresh_data(self):
        count, total = storage_stats()
        if total != self._last_total:
            self._last_total = total
            self._animate_balance(total)
        else:
            self.balance_value.setText(human_size(total))
        self.stat_files.setText(str(count))
        self.stat_sections.setText(str(len(self.config.get("items", []))))
        hotkey_text = HotkeyCapture._format_value(self.config.get("hotkey", "")) or "—"
        self.stat_hotkey.setText(hotkey_text)
        self.summary_hotkey.setText(hotkey_text)
        self.summary_accent.setText(str(self.theme.get("accent", "")).upper())
        self._update_tg_label()
        self.refresh_cards()
        self.refresh_storage_page()

    def _animate_balance(self, total):
        anim = QVariantAnimation(self)
        anim.setDuration(450)
        anim.setStartValue(0.0)
        anim.setEndValue(float(total))
        anim.setEasingCurve(QEasingCurve.OutCubic)
        anim.valueChanged.connect(lambda v: self.balance_value.setText(human_size(int(v))))
        anim.start(QVariantAnimation.DeleteWhenStopped)

    def show_toast(self, message):
        self.toast.show_message(message)

    def showEvent(self, event):
        super().showEvent(event)
        self.refresh_data()
        QTimer.singleShot(0, self.toast.reposition)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self.toast.isVisible():
            self.toast.reposition()
        self._layout_timer.start()

    # ------------------------------------------------------------------
    def _emit_theme(self):
        self.themePreview.emit(dict(self.theme))

    def _detect_preset(self):
        color_keys = [k for k, _ in COLOR_FIELDS]
        for preset in THEME_PRESETS:
            pt = preset["theme"]
            if all(str(self.theme.get(k, "")).lower() == str(pt.get(k, "")).lower() for k in color_keys):
                return preset
        return None

    def _sync_preset_highlight(self):
        if not hasattr(self, "preset_cards"):
            return
        matched = self._detect_preset()
        matched_id = matched["id"] if matched else None
        for pid, card in self.preset_cards.items():
            card.set_active(pid == matched_id)
        if hasattr(self, "preset_badge"):
            self.preset_badge.setText(matched["name"] if matched else "Своя тема")

    def _apply_preset(self, preset):
        for key, value in preset["theme"].items():
            self.theme[key] = value
        for key, row in self.color_rows.items():
            row.set_value(self.theme.get(key, DEFAULT_THEME[key]))
        if self._active_key and self.picker.isVisible():
            row = self.color_rows.get(self._active_key)
            if row is not None:
                self.picker.set_color(_safe_color(row.resolved()))
        self.summary_accent.setText(str(self.theme.get("accent", "")).upper())
        self._sync_preset_highlight()
        self._mark_dirty()
        self._emit_theme()

    def _on_color_changed(self, key, value):
        if key not in self.theme:
            return
        self.theme[key] = value
        if key == "accent" and str(self.theme.get("button_text", "auto")).lower() == "auto":
            row = self.color_rows.get("button_text")
            if row is not None:
                row.set_value("auto")
        self.summary_accent.setText(str(self.theme.get("accent", "")).upper())
        self._sync_preset_highlight()
        self._mark_dirty()
        self._emit_theme()

    def _open_picker(self, key):
        row = self.color_rows.get(key)
        if row is None:
            return
        self._active_key = key
        self.picker.title.setText(dict(COLOR_FIELDS).get(key, "Палитра"))
        self.picker.set_color(_safe_color(row.resolved()))
        index = self.colors_layout.indexOf(row)
        self.colors_layout.insertWidget(index + 1, self.picker)
        self.picker.show()

    def _on_picker_color(self, color):
        key = self._active_key
        if not key or key not in self.theme:
            return
        self.theme[key] = color.name()
        row = self.color_rows.get(key)
        if row is not None:
            row.set_value(color.name())
        if key == "accent" and str(self.theme.get("button_text", "auto")).lower() == "auto":
            btn_row = self.color_rows.get("button_text")
            if btn_row is not None:
                btn_row.set_value("auto")
        self.summary_accent.setText(str(self.theme.get("accent", "")).upper())
        self._sync_preset_highlight()
        self._mark_dirty()
        self._emit_theme()

    def _close_picker(self):
        self.picker.hide()
        self._active_key = None

    def _on_size_changed(self, *_):
        self.theme["radius"] = self.radius_spin.value()
        self.theme["sidebar_width"] = self.sidebar_spin.value()
        self.theme["card_height"] = self.card_spin.value()
        self._apply_sizes()
        self._mark_dirty()
        self._emit_theme()

    def _apply_sizes(self):
        height = int(self.theme.get("card_height", 136))
        for widget in getattr(self, "_cards", []):
            widget.setMinimumHeight(height)
        self._relayout()

    def _refresh_nav_icons(self):
        if not hasattr(self, "nav_buttons"):
            return
        accent = self.theme.get("accent", "#F47B20")
        muted = self.theme.get("text_muted", "#9BA3B4")
        active_idx = self.pages.currentIndex() if hasattr(self, "pages") else 0
        for i, button in enumerate(self.nav_buttons):
            icon_kind, _ = self._nav_meta[i]
            button.setIcon(make_nav_icon(icon_kind, accent if i == active_idx else muted, size=18))
        if hasattr(self, "brand_icon"):
            self.brand_icon.set_color(accent)

    def select_page(self, index):
        self.pages.setCurrentIndex(index)
        for i, button in enumerate(self.nav_buttons):
            button.setChecked(i == index)
        self._refresh_nav_icons()
        self._fade_page(self.pages.currentWidget())

    def _fade_page(self, widget):
        if widget is None:
            return
        previous = getattr(self, "_page_anim", None)
        if previous is not None:
            try:
                previous.stop()
            except RuntimeError:
                pass
        self._page_anim = None

        effect = QGraphicsOpacityEffect(widget)
        widget.setGraphicsEffect(effect)
        anim = QPropertyAnimation(effect, b"opacity", self)
        anim.setDuration(190)
        anim.setStartValue(0.0)
        anim.setEndValue(1.0)
        anim.setEasingCurve(QEasingCurve.OutCubic)
        anim.finished.connect(lambda w=widget: self._clear_effect(w))
        self._page_anim = anim
        anim.start(QPropertyAnimation.DeleteWhenStopped)

    def reset_all(self):
        if not self._reset_armed:
            self._reset_armed = True
            self.reset_btn.setText("Нажмите ещё раз, чтобы сбросить")
            QTimer.singleShot(4000, self._disarm_reset)
            return
        self._disarm_reset()
        self.config = json.loads(json.dumps(DEFAULT_CONFIG))
        self.theme = dict(DEFAULT_THEME)
        self._saved = True
        self.configChanged.emit(self.config)
        self.show_toast("Настройки сброшены")
        self.close()

    def _disarm_reset(self):
        self._reset_armed = False
        if hasattr(self, "reset_btn"):
            self.reset_btn.setText("Сбросить всё")

    def populate_items(self):
        self.items_list.blockSignals(True)
        self.items_list.clear()
        for item in self.config.get("items", []):
            label = f"{item.get('icon', '•')}   {item.get('name', 'Раздел')}    ·    {item.get('kind', 'custom')}"
            li = QListWidgetItem(label)
            li.setData(Qt.UserRole, item)
            li.setFlags(li.flags() | Qt.ItemIsUserCheckable | Qt.ItemIsDragEnabled | Qt.ItemIsDropEnabled)
            li.setCheckState(Qt.Checked if item.get("enabled", True) else Qt.Unchecked)
            self.items_list.addItem(li)
        self.items_list.blockSignals(False)

    def add_item(self):
        name = self.new_name.text().strip()
        if not name:
            return
        kind = self.new_kind.currentData()
        icon = {"converter": "⇄", "notes": "✎", "storage": "▤", "dashboard": "⚙"}.get(kind, "•")
        item = {"name": name, "kind": kind, "icon": icon, "enabled": True}
        li = QListWidgetItem(f"{icon}   {name}    ·    {kind}")
        li.setData(Qt.UserRole, item)
        li.setFlags(li.flags() | Qt.ItemIsUserCheckable | Qt.ItemIsDragEnabled | Qt.ItemIsDropEnabled)
        li.setCheckState(Qt.Checked)
        self.items_list.addItem(li)
        self.new_name.clear()
        self._mark_dirty()

    def remove_item(self):
        row = self.items_list.currentRow()
        if row >= 0:
            self.items_list.takeItem(row)
            self._mark_dirty()

    def save(self):
        hotkey_value = self.hotkey.value().strip()
        if not hotkey_value:
            self.footer_note.setText("⚠️ Горячая клавиша не назначена — нажмите на поле и введите комбинацию.")
            return
        self.config["hotkey"] = hotkey_value
        items = []
        for i in range(self.items_list.count()):
            li = self.items_list.item(i)
            item = li.data(Qt.UserRole).copy()
            item["enabled"] = li.checkState() == Qt.Checked
            items.append(item)
        self.config["items"] = items
        self.config["theme"] = dict(self.theme)
        save_config(self.config)
        self._saved = True
        self._clear_dirty()
        self.configChanged.emit(self.config)
        self.refresh_data()
        self.show_toast("Настройки сохранены")

    def closeEvent(self, event):
        if not self._saved:
            self.themePreview.emit(dict(self._original_theme))
        super().closeEvent(event)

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

    def _wait_for_previous_instance(self):
        raw = os.environ.pop("ATLAS_WAIT_PID", "")
        if not raw:
            return
        try:
            pid = int(raw)
        except ValueError:
            return
        for _ in range(100):
            if not _pid_alive(pid):
                log_error(f"Previous instance {pid} exited")
                return
            time.sleep(0.1)
        log_error(f"Previous instance {pid} still alive after 10s")

    def __init__(self, app):
        super().__init__()
        self.app = app
        self.dashboard = None
        self.update_dialog = None
        self.config = load_config()
        apply_style(self.app, theme_of(self.config))
        self.radial = RadialMenu(self.config)
        self.radial.selected.connect(self.open_section)
        self.notes = None
        self.active_dialog = None
        self.converter = None
        self.storage = None
        self.dashboard = None
        self._pending_theme = None
        self._style_timer = QTimer(self)
        self._style_timer.setSingleShot(True)
        self._style_timer.setInterval(50)
        self._style_timer.timeout.connect(self._flush_style)
        self._reminder_timer = QTimer(self)
        self._reminder_timer.setInterval(30000)
        self._reminder_timer.timeout.connect(self._check_reminders)
        self._reminder_timer.start()
        self.bridge = HotkeyBridge()
        self.bridge.activated.connect(self.toggle_radial)
        self.hotkey_filter = WindowsHotkeyFilter(self.bridge.activated.emit)
        self.app.installNativeEventFilter(self.hotkey_filter)
        self._update_thread = None
        self._update_worker = None
        self._update_manual = False

        self.tray = QSystemTrayIcon(make_icon(theme_of(self.config)["accent"]), app)
        menu = QMenu()
        open_action = QAction("Открыть", menu)
        open_action.triggered.connect(self.open_dashboard)
        exit_action = QAction("Выход", menu)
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

        self.webview = AtlasWebViewServer(self)
        self.webview.signals.themeUpdated.connect(self.apply_config)
        self.webview.signals.radialRequested.connect(self.toggle_radial)
        self._wait_for_previous_instance()
        self.register_hotkey()
        QTimer.singleShot(1500, self.check_updates)

    def _check_reminders(self):
        notes = load_notes()
        chat_id = (self.config.get("telegram") or {}).get("chat_id")
        if not chat_id:
            return
        now = datetime.now().timestamp()
        changed = False
        for note in notes:
            if note.get("sent") or not note.get("notify"):
                continue
            due = note.get("due")
            if not due or due > now:
                continue
            try:
                atlas_api(self.config, "/api/atlas/remind",
                          {"chat_id": chat_id, "text": note.get("text", "")})
                note["sent"] = True
                changed = True
            except Exception as exc:
                log_error("Reminder failed: " + repr(exc))
        if changed:
            save_notes(notes)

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
                  "semicolon": 0xBA, "equal": 0xBB, "comma": 0xBC, "minus": 0xBD,
                  "period": 0xBE, "slash": 0xBF, "grave": 0xC0, "leftbracket": 0xDB,
                  "backslash": 0xDC, "rightbracket": 0xDD, "apostrophe": 0xDE}
        for part in parts:
            if part in aliases:
                mods |= aliases[part]
            else:
                if key is not None:
                    raise ValueError("Укажите одну основную клавишу.")
                if part.startswith("vk_") and len(part) == 5:
                    try:
                        key = int(part[3:], 16)
                    except ValueError:
                        key = None
                elif len(part) == 1 and part.isascii() and part.isalnum():
                    key = ord(part.upper())
                elif len(part) == 1 and part in "йцукенгшщзхъфывапролджэячсмитьбюё":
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
            raise ValueError("Для глобальной горячей клавиши нужен модификатор: "
                             "Ctrl, Alt, Shift или Win. Например: Ctrl+G.")
        return mods, key

    def register_hotkey(self, attempt=0, gen=None):
        if attempt == 0:
            self._hotkey_gen = getattr(self, "_hotkey_gen", 0) + 1
            gen = self._hotkey_gen
        elif gen is not None and gen != getattr(self, "_hotkey_gen", 0):
            return
        value = (self.config.get("hotkey") or "ctrl+space").strip().lower()
        try:
            ctypes.windll.user32.UnregisterHotKey(None, 1)
        except Exception:
            pass
        try:
            mods, key = self.parse_hotkey(value)
            if ctypes.windll.user32.RegisterHotKey(None, 1, mods, key):
                self._active_hotkey = value
                if getattr(self, "tray", None) is not None:
                    self.tray.setToolTip("ATLAS · " + HotkeyCapture._format_value(value))
                log_error(f"Hotkey registered: {value}")
                return
            if attempt < 8:
                log_error(f"Hotkey busy, retry {attempt + 1}")
                QTimer.singleShot(400, lambda g=gen, a=attempt + 1: self.register_hotkey(a, g))
                return
            raise OSError("Windows не зарегистрировала комбинацию: она может быть занята.")
        except Exception as exc:
            log_error(f"Hotkey registration failed for {value}: {exc!r}")
            QTimer.singleShot(500, lambda msg=str(exc), val=value: QMessageBox.warning(
                None, "Горячая клавиша ATLAS",
                f"Не удалось зарегистрировать «{HotkeyCapture._format_value(val)}».\n{msg}\n\n"
                "Откройте настройки и попробуйте Ctrl+Shift+Space."))

    def check_updates(self, manual=False):
        if self._update_thread is not None:
            return
        self._update_manual = manual
        worker = UpdateCheckWorker(self.config)
        thread = QThread(self)
        worker.moveToThread(thread)
        thread.started.connect(worker.run)
        worker.finished.connect(self._on_update_result)
        worker.finished.connect(thread.quit)
        thread.finished.connect(thread.deleteLater)
        thread.finished.connect(self._reset_update_thread)
        self._update_worker = worker
        self._update_thread = thread
        thread.start()

    def _on_update_result(self, info):
        manual = self._update_manual
        log_error(f"Update check: {info.get('version') if info else 'up to date'}")
        if not info:
            if manual and self.dashboard is not None:
                self.dashboard.show_toast("Обновлений нет")
            return
        if self.update_dialog is not None:
            try:
                self.update_dialog.close()
            except RuntimeError:
                pass
        self.update_dialog = UpdateDialog(info)
        self.update_dialog.show()
        self.update_dialog.raise_()
        self.update_dialog.activateWindow()


    def _reset_update_thread(self):
        self._update_thread = None
        self._update_worker = None

    def _visible_dialog(self):
        for dialog in (self.dashboard, self.converter, self.storage, self.notes):
            if dialog is not None and dialog.isVisible():
                return dialog
        return None

    def toggle_radial(self):
        if self.radial.isVisible():
            self.radial.fade_close()
            return
        dialog = self._visible_dialog()
        if dialog is not None:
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
        page_map = {
            "converter": "converter",
            "storage": "storage",
            "notes": "notes",
            "dashboard": "settings",
            "overview": "overview",
        }
        if kind in page_map and self.webview.open_window(page_map[kind]):
            if self.radial.isVisible():
                self.radial.fade_close()
            return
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
        elif kind == "notes":
            if self.notes is None:
                self.notes = NotesDialog(self.config)
            else:
                self.notes.config = self.config
            self._show_dialog(self.notes)

    def open_dashboard(self):
        if self.webview.open_window("overview"):
            if self.radial.isVisible():
                self.radial.fade_close()
            return
        if self.dashboard is not None and self.dashboard.isVisible():
            self.dashboard.raise_()
            self.dashboard.activateWindow()
            return
        self.dashboard = Dashboard(self.config)
        self.dashboard.configChanged.connect(self.apply_config)
        self.dashboard.sectionRequested.connect(self._open_from_dashboard)
        self.dashboard.themePreview.connect(self._queue_style)
        self.dashboard.updateRequested.connect(lambda: self.check_updates(manual=True))
        self._show_dialog(self.dashboard)

    def _queue_style(self, theme):
        self._pending_theme = theme
        if not self._style_timer.isActive():
            self._style_timer.start()

    def _flush_style(self):
        if self._pending_theme is None:
            return
        theme = self._pending_theme
        apply_style(self.app, theme)
        for dlg in (self.dashboard, self.converter, self.storage, self.notes):
            if dlg is not None and dlg.isVisible():
                apply_dwm_chrome(dlg, theme)
                dlg.update()
        if self.dashboard is not None and hasattr(self.dashboard, "_refresh_nav_icons"):
            self.dashboard._refresh_nav_icons()
        self._pending_theme = None

    def _open_from_dashboard(self, kind):
        if kind == "dashboard":
            return
        self.dashboard.close()
        QTimer.singleShot(190, lambda: self.open_section(kind))

    def apply_config(self, config):
        self.config = config
        self.radial.config = config
        self.radial.update()
        apply_style(self.app, theme_of(config))
        self.tray.setIcon(make_icon(theme_of(config)["accent"]))
        new_hotkey = (config.get("hotkey") or "ctrl+space").strip().lower()
        if new_hotkey != getattr(self, "_active_hotkey", None):
            self.register_hotkey()

    def exit_app(self):
        try:
            self.webview.stop()
        except Exception:
            pass
        try:
            ctypes.windll.user32.UnregisterHotKey(None, 1)
        except Exception:
            pass
        self.tray.hide()
        self.app.quit()


def _mix(a, b, t):
    return QColor(
        round(a.red() + (b.red() - a.red()) * t),
        round(a.green() + (b.green() - a.green()) * t),
        round(a.blue() + (b.blue() - a.blue()) * t),
    )


def _safe_color(value, fallback="#F47B20"):
    color = QColor(value) if value else QColor(fallback)
    return color if color.isValid() else QColor(fallback)


def _contrast_text(color):
    """Pick black or white for maximum readability on the given background."""
    color = _safe_color(color)
    luminance = 0.2126 * color.redF() + 0.7152 * color.greenF() + 0.0722 * color.blueF()
    return "#000000" if luminance > 0.55 else "#FFFFFF"


def build_palette(theme):
    """Derive every tint the stylesheet needs from the theme colours (dark & light aware)."""
    accent = _safe_color(theme.get("accent"))
    bg = _safe_color(theme.get("background"), "#0B0C10")
    surface = _safe_color(theme.get("surface"), "#13151B")
    surface_alt = _safe_color(theme.get("surface_alt"), "#191C24")
    sidebar = _safe_color(theme.get("sidebar"), "#0F1116")
    border = _safe_color(theme.get("border"), "#262A36")
    text = _safe_color(theme.get("text"), "#F1F3F7")
    muted = _safe_color(theme.get("text_muted"), "#9BA3B4")
    dim = _safe_color(theme.get("text_dim"), "#6E7687")
    white = QColor("#FFFFFF")
    black = QColor("#000000")
    is_light = bg.lightness() > 140

    raw_button_text = theme.get("button_text", "auto")
    if str(raw_button_text).lower() in ("auto", "", "none"):
        button_text = _contrast_text(accent)
    else:
        button_text = _safe_color(raw_button_text, "#FFFFFF").name()

    badge_ok_fg = "#15803D" if is_light else "#6EE7B7"
    badge_ok_bg = _mix(QColor("#22C55E"), surface, 0.87).name()
    badge_ok_bd = _mix(QColor("#22C55E"), surface, 0.68).name()
    input_bg = _mix(surface, white, 0.35).name() if is_light else _mix(bg, black, 0.18).name()
    input_focus = _mix(surface, white, 0.50).name() if is_light else _mix(surface_alt, accent, 0.08).name()
    surface_end = _mix(surface, bg, 0.42).name()
    card_top = _mix(surface_alt, white, 0.04 if not is_light else 0.65).name()
    card_bottom = _mix(surface, bg, 0.25 if not is_light else 0.12).name()
    card_hover_top = _mix(surface_alt, accent, 0.09).name()
    card_hover_bottom = _mix(surface, accent, 0.04).name()
    balance_top = _mix(surface_alt, accent, 0.14 if is_light else 0.12).name()
    balance_bottom = _mix(surface, bg, 0.30 if not is_light else 0.18).name()
    nav_hover = _mix(sidebar, text, 0.06).name()
    scroll_handle = _mix(border, muted, 0.30).name()

    return {
        "accent": accent.name(),
        "button_text": button_text,
        "accent_hover": _mix(accent, white if not is_light else black, 0.14).name(),
        "accent_press": _mix(accent, black, 0.22).name(),
        "accent_text": _mix(accent, black, 0.18).name() if is_light else _mix(accent, white, 0.32).name(),
        "accent_soft": _mix(accent, surface, 0.88 if is_light else 0.84).name(),
        "accent_soft_hover": _mix(accent, surface, 0.80 if is_light else 0.74).name(),
        "accent_border": _mix(accent, border, 0.42).name(),
        "accent_border_soft": _mix(accent, border, 0.62).name(),
        "accent_dim": _mix(accent, bg, 0.22).name(),
        "accent_selection": _mix(accent, surface, 0.68).name(),
        "bg": bg.name(),
        "surface": surface.name(),
        "surface_alt": surface_alt.name(),
        "surface_end": surface_end,
        "surface_hover": _mix(surface_alt, text, 0.06).name(),
        "card_top": card_top,
        "card_bottom": card_bottom,
        "card_hover_top": card_hover_top,
        "card_hover_bottom": card_hover_bottom,
        "balance_top": balance_top,
        "balance_bottom": balance_bottom,
        "sidebar": sidebar.name(),
        "nav_hover": nav_hover,
        "border": border.name(),
        "border_soft": _mix(border, bg, 0.40).name(),
        "input_bg": input_bg,
        "input_focus": input_focus,
        "text": text.name(),
        "text_muted": muted.name(),
        "text_dim": dim.name(),
        "text_soft": _mix(text, bg, 0.28).name(),
        "badge_ok_fg": badge_ok_fg,
        "badge_ok_bg": badge_ok_bg,
        "badge_ok_bd": badge_ok_bd,
        "scroll_handle": scroll_handle,
        "font": _pick_modern_font(str(theme.get("font_family", "Segoe UI")).replace("'", "")),
        "font_size": str(theme.get("font_size", 10)),
        "radius": str(theme.get("radius", 14)),
    }


BASE_COLOR_MAP = {
    "#07060B": "bg",
    "#0B0910": "bg",
    "#100D18": "sidebar",
    "#100D17": "surface",
    "#0E0C14": "surface",
    "#141019": "surface",
    "#171320": "surface_alt",
    "#15111C": "surface_alt",
    "#16121D": "surface_alt",
    "#1B1424": "surface_alt",
    "#191320": "surface_hover",
    "#221A2A": "surface_hover",
    "#150F19": "surface_alt",
    "#241E31": "border",
    "#2A2236": "border",
    "#2C2438": "border",
    "#2E2439": "border",
    "#3B3147": "border",
    "#E9E4F0": "text",
    "#F5F1F8": "text",
    "#F0EAF5": "text",
    "#F2ECF7": "text",
    "#E4DDEC": "text",
    "#DCD5E5": "text",
    "#CFC7D9": "text",
    "#B3A9BE": "text_muted",
    "#948BA0": "text_muted",
    "#9E94AA": "text_muted",
    "#A096AC": "text_muted",
    "#A9A1B4": "text_muted",
    "#B6ACC2": "text_muted",
    "#8C8398": "text_muted",
    "#7C7288": "text_dim",
}


def apply_style(app, theme=None):
    theme = normalize_theme(theme)
    CURRENT_THEME.clear()
    CURRENT_THEME.update(theme)
    pal = build_palette(theme)
    sheet = """
    QWidget { color: @TEXT@; font-family: 'Segoe UI'; font-size: 10pt; }
    QDialog, QMainWindow { background: @BG@; }
    QWidget#mainContent { background: @BG@; }

    /* ---------- Sidebar ---------- */
    QFrame#sidebar { background: qlineargradient(x1:0,y1:0,x2:0,y2:1, stop:0 @SIDEBAR@, stop:1 @BG@); border-right: 1px solid @BORDER_SOFT@; }
    QLabel#brand { font-size: 21pt; font-weight: 800; letter-spacing: 2.2px; color: @ACCENT@; }
    QLabel#eyebrow { color: @TEXT_DIM@; font-size: 7pt; font-weight: 700; letter-spacing: 1.8px; }
    QLabel#sidebarStatus { color: @ACCENT_TEXT@; background: @ACCENT_SOFT@; border: 1px solid @ACCENT_BORDER_SOFT@; border-radius: 10px; padding: 9px 12px; font-size: 8pt; font-weight: 700; }
    QPushButton#navButton { text-align: left; background: transparent; border: 1px solid transparent; color: @TEXT_MUTED@; padding: 11px 14px; font-weight: 600; border-radius: 10px; }
    QPushButton#navButton:hover { background: @NAV_HOVER@; border-color: @BORDER_SOFT@; color: @TEXT@; }
    QPushButton#navButton:checked { background: @ACCENT_SOFT@; border: 1px solid @ACCENT_BORDER_SOFT@; color: @ACCENT_TEXT@; font-weight: 700; }

    /* ---------- Typography ---------- */
    QLabel#heading { font-size: 23pt; font-weight: 700; color: @TEXT@; }
    QLabel#sectionTitle { color: @TEXT@; font-size: 12pt; font-weight: 700; }
    QLabel#muted { color: @TEXT_MUTED@; }
    QLabel#hint { color: @TEXT_DIM@; font-size: 9pt; }
    QLabel#statusPill { color: @TEXT_MUTED@; background: @SURFACE@; border: 1px solid @BORDER@; border-radius: 12px; padding: 6px 12px; font-size: 8pt; font-weight: 600; }
    QLabel#pill { background: @ACCENT_SOFT@; border: 1px solid @ACCENT_BORDER_SOFT@; border-radius: 10px; padding: 6px 12px; color: @ACCENT_TEXT@; font-size: 9pt; font-weight: 700; }
    QLabel#pathBox { background: @INPUT_BG@; border: 1px solid @BORDER@; border-radius: 10px; padding: 12px 14px; color: @TEXT_MUTED@; font-family: 'Consolas'; font-size: 9pt; }

    /* ---------- Balance / Hero block ---------- */
    QFrame#balanceCard { background: qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 @BALANCE_TOP@, stop:1 @BALANCE_BOTTOM@); border: 1px solid @BORDER@; border-radius: 18px; }
    QLabel#balanceValue { color: @ACCENT@; font-size: 31pt; font-weight: 800; letter-spacing: -0.3px; }
    QLabel#statValue { color: @TEXT@; font-size: 13pt; font-weight: 700; }
    QFrame#vDivider { background: @BORDER@; border: none; }

    /* ---------- Section cards ---------- */
    QFrame#sectionCard { background: transparent; border: none; }
    QLabel#cardIcon { background: @ACCENT_SOFT@; border: 1px solid @ACCENT_BORDER_SOFT@; border-radius: 11px; color: @ACCENT_TEXT@; font-size: 15pt; }
    QLabel#cardTitle { color: @TEXT@; font-size: 12pt; font-weight: 700; }
    QLabel#cardValue { color: @TEXT_MUTED@; font-size: 9pt; font-weight: 600; }
    QLabel#cardArrow { color: @ACCENT_TEXT@; font-size: 11pt; font-weight: 700; }
    QLabel#cardBadge { color: @BADGE_OK_FG@; background: @BADGE_OK_BG@; border: 1px solid @BADGE_OK_BD@; border-radius: 9px; padding: 3px 9px; font-size: 7pt; font-weight: 700; letter-spacing: 0.4px; }
    QLabel#cardBadgeOff { color: @TEXT_DIM@; background: @SURFACE_ALT@; border: 1px solid @BORDER@; border-radius: 9px; padding: 3px 9px; font-size: 7pt; font-weight: 700; letter-spacing: 0.4px; }

    /* ---------- Theme preset cards ---------- */
    QFrame#presetCard { background: @SURFACE_ALT@; border: 1px solid @BORDER@; border-radius: 12px; }
    QFrame#presetCard:hover { background: @SURFACE_HOVER@; border: 1px solid @ACCENT_BORDER@; }
    QFrame#presetCard[active="true"] { background: @ACCENT_SOFT@; border: 1.5px solid @ACCENT@; }
    QLabel#presetTitle { color: @TEXT@; font-size: 9pt; font-weight: 700; }
    QLabel#presetSub { color: @TEXT_DIM@; font-size: 8pt; }

    /* ---------- Surfaces ---------- */
    QFrame#surfaceCard { background: qlineargradient(x1:0,y1:0,x2:0,y2:1, stop:0 @SURFACE@, stop:1 @SURFACE_END@); border: 1px solid @BORDER@; border-radius: 16px; }
    QFrame#dropFrame { background: @INPUT_BG@; border: 1.5px dashed @ACCENT_BORDER@; border-radius: 16px; }
    QFrame#dropFrame[active="true"] { background: @ACCENT_SOFT@; border: 1.5px solid @ACCENT@; }
    QLabel#dropSymbol { color: @ACCENT@; font-size: 30pt; font-weight: 300; }
    QLabel#dropTitle { color: @TEXT@; font-size: 12pt; font-weight: 600; }

    /* ---------- Toast ---------- */
    QFrame#toast { background: @SURFACE_ALT@; border: 1px solid @ACCENT_BORDER@; border-radius: 12px; }
    QLabel#toastDot { background: @ACCENT@; border-radius: 5px; }
    QLabel#toastText { color: @TEXT@; font-size: 9pt; font-weight: 600; }

    /* ---------- Controls ---------- */
    QPushButton { background: @SURFACE_ALT@; border: 1px solid @BORDER@; border-radius: 10px; padding: 9px 15px; color: @TEXT@; font-weight: 600; }
    QPushButton:hover { background: @SURFACE_HOVER@; border-color: @ACCENT_BORDER@; }
    QPushButton:disabled { color: @TEXT_DIM@; border-color: @BORDER_SOFT@; }
    QPushButton#primary { background: @ACCENT@; border: 1px solid @ACCENT@; color: @BUTTON_TEXT@; font-weight: 700; padding: 11px 20px; border-radius: 10px; }
    QPushButton#primary:hover { background: @ACCENT_HOVER@; border-color: @ACCENT_HOVER@; }
    QPushButton#primary:pressed { background: @ACCENT_PRESS@; border-color: @ACCENT_PRESS@; }
    QPushButton#secondary { background: @ACCENT_SOFT@; border: 1px solid @ACCENT_BORDER_SOFT@; color: @ACCENT_TEXT@; font-weight: 700; border-radius: 10px; }
    QPushButton#secondary:hover { background: @ACCENT_SOFT_HOVER@; border-color: @ACCENT@; }
    QPushButton#subtle, QPushButton#textButton { background: transparent; border: 1px solid transparent; color: @TEXT_MUTED@; }
    QPushButton#subtle:hover, QPushButton#textButton:hover { color: @ACCENT_TEXT@; background: @ACCENT_SOFT@; border-color: @ACCENT_BORDER_SOFT@; }

    QLineEdit, QComboBox, QSpinBox, QDateTimeEdit, QTextEdit { background: @INPUT_BG@; border: 1px solid @BORDER@; border-radius: 10px; padding: 9px 12px; color: @TEXT@; selection-background-color: @ACCENT_SELECTION@; selection-color: @TEXT@; }
    QLineEdit:focus, QComboBox:focus, QSpinBox:focus, QDateTimeEdit:focus, QTextEdit:focus { border: 1px solid @ACCENT@; background: @INPUT_FOCUS@; }
    QLineEdit#hotkeyInput { background: @INPUT_BG@; border: 1.5px solid @ACCENT_BORDER@; color: @ACCENT_TEXT@; font-size: 13pt; font-weight: 800; padding: 14px; border-radius: 12px; selection-background-color: @ACCENT_SELECTION@; }
    QLineEdit#hotkeyInput:focus { border: 1.5px solid @ACCENT@; background: @ACCENT_SOFT@; }
    QComboBox QAbstractItemView { background: @SURFACE@; border: 1px solid @BORDER@; border-radius: 8px; padding: 4px; color: @TEXT@; selection-background-color: @ACCENT_SOFT_HOVER@; selection-color: @ACCENT_TEXT@; }

    QListWidget { background: @INPUT_BG@; border: 1px solid @BORDER@; border-radius: 12px; padding: 8px; color: @TEXT@; }
    QListWidget::item { background: @SURFACE@; border: 1px solid @BORDER_SOFT@; border-radius: 10px; padding: 10px 12px; margin: 3px 2px; color: @TEXT@; }
    QListWidget::item:hover { background: @SURFACE_ALT@; border-color: @BORDER@; }
    QListWidget::item:selected { border: 1px solid @ACCENT_BORDER@; background: @ACCENT_SOFT@; color: @TEXT@; }

    QProgressBar { background: @SURFACE_ALT@; border: 1px solid @BORDER@; border-radius: 5px; height: 8px; text-align: center; }
    QProgressBar::chunk { background: @ACCENT@; border-radius: 4px; }
    QMenu { background: @SURFACE@; border: 1px solid @BORDER@; border-radius: 10px; padding: 6px; color: @TEXT@; }
    QMenu::item { padding: 8px 24px; border-radius: 6px; }
    QMenu::item:selected { background: @ACCENT_SOFT@; color: @ACCENT_TEXT@; }
    QMessageBox { background: @BG@; color: @TEXT@; }
    QScrollBar:vertical { background: transparent; width: 8px; margin: 4px 1px; }
    QScrollBar::handle:vertical { background: @SCROLL_HANDLE@; border-radius: 4px; min-height: 28px; }
    QScrollBar::handle:vertical:hover { background: @ACCENT_BORDER@; }
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0px; }
    QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: transparent; }

    /* ---------- Theme editor ---------- */
    QScrollArea#themeScroll { background: transparent; border: none; }
    QScrollArea#themeScroll > QWidget > QWidget { background: transparent; }
    QFrame#themeRow { background: @SURFACE_ALT@; border: 1px solid @BORDER_SOFT@; border-radius: 10px; }
    QFrame#themeRow:hover { border-color: @BORDER@; }
    QLabel#rowLabel { color: @TEXT@; font-weight: 600; }
    QLabel#rowHex { color: @TEXT_MUTED@; font-size: 9pt; font-family: 'Consolas'; }
    QPushButton#swatchButton { border: 1px solid @BORDER@; border-radius: 6px; padding: 0; }
    QPushButton#autoButton { background: transparent; border: 1px solid @BORDER@; border-radius: 6px; padding: 3px 8px; color: @TEXT_MUTED@; font-size: 7pt; font-weight: 700; }
    QPushButton#autoButton:hover { color: @ACCENT_TEXT@; border-color: @ACCENT_BORDER@; }
    QFrame#inlinePicker { background: @SURFACE@; border: 1px solid @ACCENT_BORDER@; border-radius: 12px; }
    QFrame#linkPanel { background: @ACCENT_SOFT@; border: 1px solid @ACCENT_BORDER@; border-radius: 12px; }
    QLabel#linkCode { color: @ACCENT_TEXT@; font-size: 13pt; font-weight: 800; font-family: 'Consolas'; }
    QLabel#linkUrl { color: @TEXT_MUTED@; font-size: 9pt; }
    """
    for key, value in pal.items():
        sheet = sheet.replace("@" + key.upper() + "@", value)
    for source, key in BASE_COLOR_MAP.items():
        sheet = sheet.replace(source, pal[key])
    sheet = sheet.replace("'Segoe UI'", "'" + pal["font"] + "'")

    font_ratio = max(0.6, float(theme.get("font_size", 10)) / 10.0)
    sheet = re.sub(r"(\d+)pt",
                   lambda m: f"{max(6, round(int(m.group(1)) * font_ratio))}pt", sheet)
    radius_ratio = max(0.0, float(theme.get("radius", 14)) / 14.0)
    sheet = re.sub(r"border-radius: (\d+)px",
                   lambda m: f"border-radius: {max(0, round(int(m.group(1)) * radius_ratio))}px",
                   sheet)
    app.setStyleSheet(sheet)



# ---------------------------------------------------------------------------
# WebView Dashboard Bridge (pywebview + local loopback API)
# ---------------------------------------------------------------------------
import secrets
import threading
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, quote


def _storage_files_payload():
    files = sorted(
        [p for p in STORAGE_DIR.iterdir() if p.is_file()],
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    out = []
    total = 0
    for p in files:
        try:
            st = p.stat()
            total += st.st_size
            out.append({
                "name": p.name,
                "path": str(p),
                "ext": p.suffix.lstrip(".").upper() or "FILE",
                "size": human_size(st.st_size),
                "date": datetime.fromtimestamp(st.st_mtime).strftime("%d.%m · %H:%M"),
            })
        except OSError:
            continue
    return out, total


class WebViewSignals(QObject):
    themeUpdated = Signal(dict)
    radialRequested = Signal()


class AtlasWebViewServer:
    """Serves atlas.html (or atlas_ui.html) and a token-protected JSON API on 127.0.0.1."""

    def __init__(self, app_ref):
        self.app_ref = app_ref
        self.signals = WebViewSignals()
        self.token = secrets.token_urlsafe(24)
        self.ui_file = self._find_ui_file()
        self.port = 0
        self._server = None
        self._thread = None
        self._proc = None
        self.requested_page = None
        self.page_seq = 0

    @staticmethod
    def _find_ui_file():
        for name in ("atlas.html", "atlas_ui.html"):
            candidate = APP_ROOT / name
            if candidate.is_file():
                return candidate
        return APP_ROOT / "atlas.html"

    def start(self):
        if self._server is not None:
            return
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, fmt, *args):
                return

            def _send_json(self, code, data):
                body = json.dumps(data, ensure_ascii=False).encode("utf-8")
                self.send_response(code)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.send_header("Access-Control-Allow-Headers", "Content-Type, X-Atlas-Token")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def _authorized(self):
                return self.headers.get("X-Atlas-Token") == outer.token

            def do_OPTIONS(self):
                self.send_response(204)
                self.send_header("Access-Control-Allow-Origin", "*")
                self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
                self.send_header("Access-Control-Allow-Headers", "Content-Type, X-Atlas-Token")
                self.end_headers()

            def do_GET(self):
                parsed = urlparse(self.path)
                if parsed.path in ("/", "/atlas.html", "/atlas_ui.html"):
                    outer.ui_file = outer._find_ui_file()
                    if not outer.ui_file.is_file():
                        self._send_json(404, {"error": "atlas.html / atlas_ui.html не найден рядом с app.py"})
                        return
                    html_bytes = outer.ui_file.read_bytes()
                    self.send_response(200)
                    self.send_header("Content-Type", "text/html; charset=utf-8")
                    self.send_header("Content-Length", str(len(html_bytes)))
                    self.end_headers()
                    self.wfile.write(html_bytes)
                    return

                if parsed.path == "/api/state":
                    if not self._authorized():
                        self._send_json(403, {"error": "forbidden"})
                        return
                    cfg = outer.app_ref.config
                    files, total = _storage_files_payload()
                    self._send_json(200, {
                        "version": __version__,
                        "theme": theme_of(cfg),
                        "preset_id": cfg.get("theme_preset_id"),
                        "hotkey": cfg.get("hotkey", "ctrl+space"),
                        "items": cfg.get("items", []),
                        "notes": load_notes(),
                        "files": files,
                        "storage_size_text": human_size(total),
                        "ffmpeg": bool(find_ffmpeg()),
                        "telegram": {
                            "chat_id": (cfg.get("telegram") or {}).get("chat_id"),
                            "username": (cfg.get("telegram") or {}).get("username"),
                        },
                    })
                    return
                if parsed.path == "/api/nav":
                    if not self._authorized():
                        self._send_json(403, {"error": "forbidden"})
                        return
                    self._send_json(200, {
                        "page": outer.requested_page,
                        "seq": outer.page_seq,
                    })
                    return

                if parsed.path == "/api/logs":
                    if not self._authorized():
                        self._send_json(403, {"error": "forbidden"})
                        return
                    try:
                        text = LOG_PATH.read_text(encoding="utf-8", errors="replace") if LOG_PATH.is_file() else ""
                        lines = text.splitlines()[-250:]
                        self._send_json(200, {"ok": True, "lines": lines, "path": str(LOG_PATH)})
                    except Exception as exc:
                        self._send_json(200, {"ok": False, "error": str(exc), "lines": []})
                    return

                self._send_json(404, {"error": "not found"})

            def do_POST(self):
                if not self._authorized():
                    self._send_json(403, {"error": "forbidden"})
                    return
                parsed = urlparse(self.path)
                length = int(self.headers.get("Content-Length", "0") or "0")
                raw = self.rfile.read(length) if length > 0 else b"{}"
                try:
                    data = json.loads(raw.decode("utf-8"))
                except Exception:
                    data = {}

                if parsed.path == "/api/theme":
                    cfg = load_config()
                    preset_id = data.pop("preset_id", None)
                    t = normalize_theme({**theme_of(cfg), **data})
                    cfg["theme"] = t
                    if preset_id:
                        cfg["theme_preset_id"] = preset_id
                    save_config(cfg)
                    outer.signals.themeUpdated.emit(cfg)
                    self._send_json(200, {"ok": True})
                    return

                if parsed.path == "/api/radial/open":
                    outer.signals.radialRequested.emit()
                    self._send_json(200, {"ok": True})
                    return

                if parsed.path == "/api/notes/save_all":
                    incoming = data.get("notes") or []
                    normalized = []
                    for n in incoming:
                        normalized.append({
                            "id": str(n.get("id") or uuid.uuid4().hex),
                            "text": str(n.get("text") or ""),
                            "created": float(n.get("created") or datetime.now().timestamp()),
                            "due": n.get("due"),
                            "notify": bool(n.get("tg", n.get("notify", False))),
                            "sent": bool(n.get("sent", False)),
                        })
                    save_notes(normalized)
                    self._send_json(200, {"ok": True})
                    return

                if parsed.path == "/api/storage/add":
                    import base64
                    raw_name = Path(str(data.get("name") or "file")).name
                    safe_name = re.sub(r'[<>:"/\\|?*\x00-\x1f]+', "_", raw_name).strip(" ._") or "file"
                    b64 = str(data.get("content_b64") or "")
                    try:
                        payload = base64.b64decode(b64) if b64 else b""
                        dest = STORAGE_DIR / f"{datetime.now():%Y%m%d_%H%M%S}_{uuid.uuid4().hex[:6]}_{safe_name}"
                        dest.write_bytes(payload)
                        files, total = _storage_files_payload()
                        self._send_json(200, {
                            "ok": True,
                            "name": dest.name,
                            "files": files,
                            "storage_size_text": human_size(total),
                        })
                    except Exception as exc:
                        log_error("Storage add failed: " + repr(exc))
                        self._send_json(200, {"ok": False, "error": str(exc)})
                    return

                if parsed.path == "/api/storage/open":
                    target = Path(str(data.get("path") or ""))
                    try:
                        if not target.is_file() or target.resolve().parent != STORAGE_DIR.resolve():
                            self._send_json(404, {"ok": False, "error": "Файл не найден на полке"})
                            return
                        if sys.platform == "win32":
                            os.startfile(str(target))
                        else:
                            webbrowser.open(target.as_uri())
                        self._send_json(200, {"ok": True})
                    except Exception as exc:
                        log_error("Storage open failed: " + repr(exc))
                        self._send_json(200, {"ok": False, "error": str(exc)})
                    return

                if parsed.path == "/api/storage/remove":
                    target = Path(str(data.get("path") or ""))
                    try:
                        if target.is_file() and target.resolve().parent == STORAGE_DIR.resolve():
                            target.unlink()
                    except Exception as exc:
                        self._send_json(500, {"error": str(exc)})
                        return
                    files, total = _storage_files_payload()
                    self._send_json(200, {"files": files, "storage_size_text": human_size(total)})
                    return

                if parsed.path == "/api/update/check":
                    try:
                        info = check_for_update(outer.app_ref.config)
                        self._send_json(200, {
                            "ok": True,
                            "current_version": __version__,
                            "update": info,
                        })
                    except Exception as exc:
                        log_error("Update check API failed: " + traceback.format_exc())
                        self._send_json(200, {
                            "ok": False,
                            "current_version": __version__,
                            "error": f"{type(exc).__name__}: {exc}",
                        })
                    return

                if parsed.path == "/api/logs/clear":
                    try:
                        if LOG_PATH.is_file():
                            LOG_PATH.write_text("", encoding="utf-8")
                        self._send_json(200, {"ok": True})
                    except Exception as exc:
                        self._send_json(200, {"ok": False, "error": str(exc)})
                    return

                if parsed.path == "/api/telegram/link/start":
                    code = "".join(random.choices("ABCDEFGHJKLMNPQRSTUVWXYZ23456789", k=8))
                    url = f"https://t.me/{ATLAS_BOT}?start={code}"
                    try:
                        atlas_api(outer.app_ref.config, "/api/atlas/link/start", {"code": code})
                    except Exception as exc:
                        log_error("Telegram link start failed: " + repr(exc))
                        self._send_json(200, {
                            "ok": False,
                            "code": code,
                            "url": url,
                            "error": f"Сервер недоступен: {exc}",
                        })
                        return
                    try:
                        opened = bool(webbrowser.open(url))
                    except Exception:
                        opened = False
                    self._send_json(200, {"ok": True, "code": code, "url": url, "opened": opened})
                    return

                if parsed.path == "/api/telegram/link/status":
                    code = str(data.get("code") or "").strip()
                    if not code:
                        self._send_json(200, {"ok": False, "linked": False, "error": "empty code"})
                        return
                    try:
                        res = atlas_api(outer.app_ref.config, f"/api/atlas/link/status?code={quote(code)}")
                    except Exception as exc:
                        log_error("Telegram link status failed: " + repr(exc))
                        self._send_json(200, {"ok": False, "linked": False, "error": f"{type(exc).__name__}: {exc}"})
                        return
                    if res.get("linked") or res.get("chat_id"):
                        cfg = load_config()
                        tg = cfg.setdefault("telegram", {})
                        tg["chat_id"] = res.get("chat_id")
                        tg["username"] = res.get("username")
                        save_config(cfg)
                        outer.app_ref.config = cfg
                        log_error(f"Telegram linked via WebView: @{tg.get('username') or tg.get('chat_id')}")
                        self._send_json(200, {
                            "ok": True,
                            "linked": True,
                            "chat_id": tg.get("chat_id"),
                            "username": tg.get("username"),
                        })
                    else:
                        self._send_json(200, {"ok": True, "linked": False})
                    return

                if parsed.path == "/api/telegram/unlink":
                    cfg = load_config()
                    tg = cfg.setdefault("telegram", {})
                    tg["chat_id"] = None
                    tg["username"] = None
                    save_config(cfg)
                    outer.app_ref.config = cfg
                    self._send_json(200, {"ok": True})
                    return

                self._send_json(404, {"error": "not found"})

        self._server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.port = self._server.server_address[1]
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)
        self._thread.start()

    def open_window(self, page="overview"):
        self.ui_file = self._find_ui_file()
        if not self.ui_file.is_file():
            log_error("atlas.html / atlas_ui.html missing next to app.py; falling back to classic Qt dashboard")
            return False
        self.start()
        self.requested_page = page
        self.page_seq += 1
        if self._proc is not None and self._proc.poll() is None:
            if sys.platform == "win32":
                try:
                    hwnd = ctypes.windll.user32.FindWindowW(None, "ATLAS")
                    if hwnd:
                        if ctypes.windll.user32.IsIconic(hwnd):
                            ctypes.windll.user32.ShowWindow(hwnd, 9)  # SW_RESTORE
                        ctypes.windll.user32.SetForegroundWindow(hwnd)
                except Exception:
                    pass
            return True
        api_base = f"http://127.0.0.1:{self.port}"
        url = (
            f"{api_base}/{self.ui_file.name}"
            f"?api={quote(api_base, safe='')}"
            f"&token={quote(self.token, safe='')}"
            f"&page={quote(page, safe='')}"
        )
        try:
            _write_atlas_ico(theme_of(self.app_ref.config).get("accent", "#F47B20"))
        except Exception as exc:
            log_error("Icon export failed: " + repr(exc))
        try:
            self._proc = subprocess.Popen(
                [sys.executable, str(Path(__file__).resolve()), "--webview", url],
                cwd=str(APP_ROOT),
            )
            return True
        except Exception as exc:
            log_error("WebView launch failed: " + repr(exc))
            return False

    def stop(self):
        if self._proc is not None and self._proc.poll() is None:
            try:
                self._proc.terminate()
            except Exception:
                pass
        if self._server is not None:
            try:
                self._server.shutdown()
            except Exception:
                pass


def _set_win_titlebar_light(is_light):
    """Switch the native Windows 10/11 titlebar between light and dark."""
    if sys.platform != "win32":
        return
    try:
        hwnd = ctypes.windll.user32.FindWindowW(None, "ATLAS")
        if not hwnd:
            return
        dark_val = ctypes.c_int(0 if is_light else 1)
        dwm = ctypes.windll.dwmapi
        for attr in (20, 19):
            dwm.DwmSetWindowAttribute(
                ctypes.c_void_p(hwnd),
                attr,
                ctypes.byref(dark_val),
                ctypes.sizeof(dark_val),
            )
    except Exception:
        pass


def _write_atlas_ico(accent="#F47B20"):
    """Save the ATLAS logo as a Windows .ico file (PNG-encoded) for the taskbar."""
    import struct
    from PySide6.QtCore import QBuffer, QIODevice
    ico_path = APP_DIR / "atlas.ico"
    icon = make_icon(accent)
    pixmap = icon.pixmap(64, 64)
    buf = QBuffer()
    buf.open(QIODevice.WriteOnly)
    pixmap.save(buf, "PNG")
    png_bytes = bytes(buf.data())
    buf.close()
    # ICONDIR (6 bytes) + ICONDIRENTRY (16 bytes) + PNG payload
    header = struct.pack("<HHH", 0, 1, 1)
    entry = struct.pack("<BBBBHHII", 64, 64, 0, 0, 1, 32, len(png_bytes), 22)
    ico_path.write_bytes(header + entry + png_bytes)
    return ico_path


def _enable_win_native_minimize(hwnd):
    """Enable full DWM window transitions, native shadow & rounded corners on frameless HWND."""
    if sys.platform != "win32" or not hwnd:
        return
    try:
        GWL_STYLE = -16
        WS_THICKFRAME = 0x00040000
        WS_MINIMIZEBOX = 0x00020000
        WS_MAXIMIZEBOX = 0x00010000
        WS_SYSMENU = 0x00080000
        WS_CAPTION = 0x00C00000
        SWP_NOMOVE = 0x0002
        SWP_NOSIZE = 0x0001
        SWP_NOZORDER = 0x0004
        SWP_NOACTIVATE = 0x0010
        SWP_FRAMECHANGED = 0x0020
        user32 = ctypes.windll.user32
        style = user32.GetWindowLongW(hwnd, GWL_STYLE)
        # Keep window frameless (no native title bar), but add DWM animation/resize flags
        new_style = (style | WS_MINIMIZEBOX | WS_MAXIMIZEBOX | WS_SYSMENU | WS_THICKFRAME) & ~WS_CAPTION
        if new_style != style:
            user32.SetWindowLongW(hwnd, GWL_STYLE, new_style)
            user32.SetWindowPos(
                hwnd, 0, 0, 0, 0, 0,
                SWP_NOMOVE | SWP_NOSIZE | SWP_NOZORDER | SWP_NOACTIVATE | SWP_FRAMECHANGED,
            )

        # Explicitly enable DWM transitions, drop shadow & Windows 11 rounded corners
        dwm = ctypes.windll.dwmapi
        force_disabled = ctypes.c_int(0)
        dwm.DwmSetWindowAttribute(
            ctypes.c_void_p(hwnd), 3,  # DWMWA_TRANSITIONS_FORCEDISABLED
            ctypes.byref(force_disabled), ctypes.sizeof(force_disabled),
        )
        corner_pref = ctypes.c_int(2)  # DWMWCP_ROUND
        dwm.DwmSetWindowAttribute(
            ctypes.c_void_p(hwnd), 33,  # DWMWA_WINDOW_CORNER_PREFERENCE
            ctypes.byref(corner_pref), ctypes.sizeof(corner_pref),
        )

        class _MARGINS(ctypes.Structure):
            _fields_ = [
                ("cxLeftWidth", ctypes.c_int),
                ("cxRightWidth", ctypes.c_int),
                ("cyTopHeight", ctypes.c_int),
                ("cyBottomHeight", ctypes.c_int),
            ]
        margins = _MARGINS(0, 0, 1, 0)
        dwm.DwmExtendFrameIntoClientArea(ctypes.c_void_p(hwnd), ctypes.byref(margins))
    except Exception:
        pass


def _apply_win_taskbar_icon(ico_path):
    """Set the custom ATLAS icon on the WebView HWND so Windows replaces the Python icon."""
    if sys.platform != "win32" or not Path(ico_path).is_file():
        return
    try:
        hwnd = ctypes.windll.user32.FindWindowW(None, "ATLAS")
        if not hwnd:
            return
        _enable_win_native_minimize(hwnd)
        IMAGE_ICON = 1
        LR_LOADFROMFILE = 0x0010
        LR_DEFAULTSIZE = 0x0040
        WM_SETICON = 0x0080
        ICON_SMALL = 0
        ICON_BIG = 1
        hicon_big = ctypes.windll.user32.LoadImageW(
            None, str(ico_path), IMAGE_ICON, 64, 64, LR_LOADFROMFILE
        )
        hicon_small = ctypes.windll.user32.LoadImageW(
            None, str(ico_path), IMAGE_ICON, 32, 32, LR_LOADFROMFILE | LR_DEFAULTSIZE
        )
        if hicon_big:
            ctypes.windll.user32.SendMessageW(hwnd, WM_SETICON, ICON_BIG, hicon_big)
        if hicon_small:
            ctypes.windll.user32.SendMessageW(hwnd, WM_SETICON, ICON_SMALL, hicon_small)
    except Exception:
        pass


def _run_webview_child(url):
    """Run pywebview in a clean dedicated frameless process with ATLAS taskbar icon."""
    if sys.platform == "win32":
        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("neirov.ATLAS.app")
        except Exception:
            pass
    try:
        import webview
    except ImportError:
        webbrowser.open(url)
        return

    ico_path = APP_DIR / "atlas.ico"
    state = {"maximized": False, "win": None, "normal_rect": None, "anim_gen": 0}

    def _get_hwnd():
        if sys.platform != "win32":
            return None
        try:
            return ctypes.windll.user32.FindWindowW(None, "ATLAS") or None
        except Exception:
            return None

    def _get_rect(hwnd):
        r = wintypes.RECT()
        ctypes.windll.user32.GetWindowRect(hwnd, ctypes.byref(r))
        return (r.left, r.top, r.right - r.left, r.bottom - r.top)

    def _get_work_area(hwnd):
        class _MONITORINFO(ctypes.Structure):
            _fields_ = [
                ("cbSize", wintypes.DWORD),
                ("rcMonitor", wintypes.RECT),
                ("rcWork", wintypes.RECT),
                ("dwFlags", wintypes.DWORD),
            ]
        hmon = ctypes.windll.user32.MonitorFromWindow(hwnd, 2)  # MONITOR_DEFAULTTONEAREST
        mi = _MONITORINFO()
        mi.cbSize = ctypes.sizeof(_MONITORINFO)
        if ctypes.windll.user32.GetMonitorInfoW(hmon, ctypes.byref(mi)):
            w = mi.rcWork
            return (w.left, w.top, w.right - w.left, w.bottom - w.top)
        return (0, 0, 1280, 720)

    def _animate_rect(hwnd, src, dst, duration=0.19):
        state["anim_gen"] += 1
        gen = state["anim_gen"]
        SWP_NOZORDER = 0x0004
        SWP_NOACTIVATE = 0x0010

        def _worker():
            sx, sy, sw, sh = src
            dx, dy, dw, dh = dst
            start = time.perf_counter()
            while True:
                if state["anim_gen"] != gen:
                    return
                t = (time.perf_counter() - start) / duration
                if t >= 1.0:
                    break
                # Ease-out cubic
                e = 1.0 - (1.0 - t) ** 3
                cx = int(round(sx + (dx - sx) * e))
                cy = int(round(sy + (dy - sy) * e))
                cw = int(round(sw + (dw - sw) * e))
                ch = int(round(sh + (dh - sh) * e))
                ctypes.windll.user32.SetWindowPos(hwnd, 0, cx, cy, cw, ch, SWP_NOZORDER | SWP_NOACTIVATE)
                time.sleep(0.012)
            if state["anim_gen"] == gen:
                ctypes.windll.user32.SetWindowPos(hwnd, 0, dx, dy, dw, dh, SWP_NOZORDER | SWP_NOACTIVATE)

        threading.Thread(target=_worker, daemon=True).start()

    class _BridgeApi:
        def set_chrome(self, is_light):
            _set_win_titlebar_light(bool(is_light))

        def minimize(self):
            hwnd = _get_hwnd()
            if hwnd is not None:
                _enable_win_native_minimize(hwnd)
                WM_SYSCOMMAND = 0x0112
                SC_MINIMIZE = 0xF020
                ctypes.windll.user32.SendMessageW(hwnd, WM_SYSCOMMAND, SC_MINIMIZE, 0)
                return
            win = state.get("win")
            if win is not None:
                win.minimize()

        def toggle_maximize(self):
            win = state.get("win")
            if win is None:
                return False
            hwnd = _get_hwnd()
            if hwnd is None:
                if state["maximized"]:
                    win.restore()
                    state["maximized"] = False
                else:
                    win.maximize()
                    state["maximized"] = True
                return state["maximized"]

            cur = _get_rect(hwnd)
            if state["maximized"]:
                target = state.get("normal_rect") or (cur[0] + 60, cur[1] + 40, 1220, 780)
                state["maximized"] = False
                _animate_rect(hwnd, cur, target, duration=0.18)
            else:
                state["normal_rect"] = cur
                target = _get_work_area(hwnd)
                state["maximized"] = True
                _animate_rect(hwnd, cur, target, duration=0.19)
            return state["maximized"]

        def restore_for_drag(self, screen_x=None, screen_y=None):
            if not state["maximized"]:
                return False
            hwnd = _get_hwnd()
            if hwnd is None:
                return False
            state["anim_gen"] += 1
            cur = _get_rect(hwnd)
            _, _, nw, nh = state.get("normal_rect") or (cur[0], cur[1], 1220, 780)
            nw = max(860, min(nw, cur[2]))
            nh = max(560, min(nh, cur[3]))
            if screen_x is not None and screen_y is not None:
                nx = int(screen_x) - nw // 2
                ny = int(screen_y) - 20
            else:
                nx = cur[0] + (cur[2] - nw) // 2
                ny = cur[1]
            SWP_NOZORDER = 0x0004
            SWP_NOACTIVATE = 0x0010
            ctypes.windll.user32.SetWindowPos(hwnd, 0, nx, ny, nw, nh, SWP_NOZORDER | SWP_NOACTIVATE)
            state["maximized"] = False
            state["normal_rect"] = (nx, ny, nw, nh)
            return True

        def close(self):
            win = state.get("win")
            if win is not None:
                win.destroy()

    win = webview.create_window(
        "ATLAS",
        url,
        width=1220,
        height=780,
        min_size=(860, 560),
        frameless=True,
        easy_drag=False,
        background_color="#000000",
        js_api=_BridgeApi(),
    )
    state["win"] = win

    def _on_shown():
        if ico_path.is_file():
            for delay in (0.15, 0.5, 1.2):
                threading.Timer(delay, _apply_win_taskbar_icon, args=(ico_path,)).start()

    try:
        win.events.shown += _on_shown
    except Exception:
        pass

    start_kwargs = {}
    if ico_path.is_file():
        start_kwargs["icon"] = str(ico_path)
    try:
        webview.start(**start_kwargs)
    except TypeError:
        webview.start()


def main():
    if len(sys.argv) >= 3 and sys.argv[1] == "--webview":
        _run_webview_child(sys.argv[2])
        return
    try:
        if sys.platform != "win32":
            raise RuntimeError("ATLAS рассчитан на Windows 10/11.")
        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("neirov.ATLAS.app")
        except Exception:
            pass
        app = QApplication(sys.argv)
        app.setApplicationName(APP_NAME)
        app.setQuitOnLastWindowClosed(False)
        apply_style(app)
        app.setWindowIcon(make_icon())
        log_error("ATLAS startup")
        removed = cleanup_backups()
        if removed:
            log_error(f"Cleaned {removed} backup files")
        log_error(f"System tray available: {QSystemTrayIcon.isSystemTrayAvailable()}")
        atlas = AtlasApp(app)
        sys.exit(app.exec())
    except Exception:
        details = traceback.format_exc()
        log_error(details)
        try:
            app = QApplication.instance() or QApplication(sys.argv)
            QMessageBox.critical(None, "ATLAS — ошибка запуска",
                                 "Не удалось запустить ATLAS. Лог: " + str(LOG_PATH) + "\n\n" + details[-2500:])
        except Exception:
            print(details)
        raise


if __name__ == "__main__":
    main()