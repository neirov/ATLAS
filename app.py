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
__version__ = "1.0.7"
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
    "background": "#07060B",
    "surface": "#141019",
    "surface_alt": "#171320",
    "sidebar": "#100D18",
    "border": "#2A2236",
    "text": "#E9E4F0",
    "text_muted": "#948BA0",
    "text_dim": "#7C7288",
    "button_text": "auto",
    "font_family": "Segoe UI",
    "font_size": 10,
    "radius": 14,
    "sidebar_width": 228,
    "card_height": 136,
}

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
        subprocess.Popen([sys.executable, str(APP_ROOT / "app.py")],
                         cwd=str(APP_ROOT), close_fds=True)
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
        subprocess.Popen([sys.executable, str(APP_ROOT / "app.py")],
                         cwd=str(APP_ROOT), close_fds=True)
    except Exception as exc:
        log_error("Restart failed: " + repr(exc))
    QApplication.quit()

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

                    grad = QLinearGradient(0, 0, self.SIZE, self.SIZE)
                    grad.setColorAt(0.0, _mix(_mix(surface, QColor("#000000"), 0.10), accent, 0.24 * t))
                    grad.setColorAt(1.0, _mix(surface, QColor("#000000"), 0.38 - 0.10 * t))
                    p.setBrush(grad)
                    edge = QColor(accent.red(), accent.green(), accent.blue(), int(95 + 130 * t))
                    p.setPen(QPen(edge, 1.15 + 0.55 * t))
                    p.drawPath(path)

                    if t > 0.02:
                        halo = QRadialGradient(float(c + math.cos(mid) * 82),
                                               float(c + math.sin(mid) * 82), 76)
                        halo.setColorAt(0, QColor(accent.red(), accent.green(), accent.blue(), int(70 * t)))
                        halo.setColorAt(1, QColor(accent.red(), accent.green(), accent.blue(), 0))
                        p.save()
                        p.setClipPath(path)
                        p.setPen(Qt.NoPen)
                        p.setBrush(halo)
                        p.drawEllipse(c - self.OUTER, c - self.OUTER, self.OUTER * 2, self.OUTER * 2)
                        p.restore()
                        p.setBrush(grad)
                        p.setPen(QPen(edge, 1.15 + 0.55 * t))
                        p.drawPath(path)

                    r = 94 + 4 * t
                    x = c + math.cos(mid) * r
                    y = c + math.sin(mid) * r
                    icon_rect = QRect(int(x - 27), int(y - 31), 54, 38)
                    label_rect = QRect(int(x - 61), int(y + 8), 122, 30)
                    p.setPen(_mix(_mix(text_color, surface, 0.25), text_color, t))
                    p.setFont(self._font_icon_active if t > 0.5 else self._font_icon)
                    p.drawText(icon_rect, Qt.AlignCenter, item.get("icon", "•"))
                    p.setPen(_mix(_mix(text_color, surface, 0.40),
                                  _mix(accent, QColor("#FFFFFF"), 0.35), t))
                    p.setFont(self._font_label)
                    p.drawText(label_rect, Qt.AlignHCenter | Qt.AlignTop, item.get("name", "Раздел"))

            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(QColor(accent.red(), accent.green(), accent.blue(), 60), 1.0))
            p.drawEllipse(c - self.OUTER - 3, c - self.OUTER - 3, (self.OUTER + 3) * 2, (self.OUTER + 3) * 2)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(accent.red(), accent.green(), accent.blue(), 225))
            p.drawEllipse(c - 3, c - self.OUTER - 5, 6, 6)

            hub = _mix(surface, QColor("#000000"), 0.55)
            hub.setAlpha(252)
            p.setBrush(hub)
            p.setPen(QPen(QColor(accent.red(), accent.green(), accent.blue(), 150), 1.4))
            p.drawEllipse(c - 47, c - 47, 94, 94)
            p.setBrush(Qt.NoBrush)
            p.setPen(QPen(QColor(accent.red(), accent.green(), accent.blue(), 120), 1.0))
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
            self._armed = True
            self._hotkey_value = ""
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
        self.setFixedHeight(44)
        self.setAttribute(Qt.WA_TranslucentBackground)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        p.setPen(QPen(QColor(108, 92, 124, 145), 1.2))
        path = QPainterPath()
        path.moveTo(0, 5)
        path.cubicTo(w * 0.25, 31, w * 0.70, 31, w, 5)
        p.drawPath(path)
        colors = [QColor("#F47B20"), QColor("#62A7E8"), QColor("#D85D78"),
                  QColor("#65B982"), QColor("#E8C36A")]
        count = max(8, w // 44)
        for i in range(count):
            x = int((i + 0.5) * w / count)
            t = x / max(1, w)
            y = int(5 + 26 * (4 * t * (1 - t)))
            color = colors[i % len(colors)]
            glow = QRadialGradient(x, y + 7, 12)
            glow.setColorAt(0, QColor(color.red(), color.green(), color.blue(), 70))
            glow.setColorAt(1, QColor(color.red(), color.green(), color.blue(), 0))
            p.setPen(Qt.NoPen)
            p.setBrush(glow)
            p.drawEllipse(x - 12, y - 5, 24, 24)
            p.setBrush(color)
            p.drawRoundedRect(x - 2.7, y, 5.4, 11, 2, 2)
            p.setBrush(QColor(255, 255, 255, 130))
            p.drawEllipse(x - 1.2, y + 1, 2, 2)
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
    """Grid card for a quick-access section."""

    activated = Signal(str)

    def __init__(self, item, value_text, height=136, parent=None):
        super().__init__(parent)
        self.setObjectName("sectionCard")
        self.setCursor(Qt.PointingHandCursor)
        self.setMinimumHeight(int(height))
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        self.kind = item.get("kind", "")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(18, 16, 18, 16)
        lay.setSpacing(8)

        top = QHBoxLayout()
        top.setSpacing(8)
        icon = QLabel(item.get("icon", "•"))
        icon.setObjectName("cardIcon")
        icon.setFixedSize(38, 38)
        icon.setAlignment(Qt.AlignCenter)
        top.addWidget(icon)
        top.addStretch()
        badge = QLabel("АКТИВНО" if item.get("enabled", True) else "СКРЫТО")
        badge.setObjectName("cardBadge" if item.get("enabled", True) else "cardBadgeOff")
        top.addWidget(badge)
        lay.addLayout(top)
        lay.addStretch()

        name = QLabel(item.get("name", "Раздел"))
        name.setObjectName("cardTitle")
        lay.addWidget(name)

        value = QLabel(value_text)
        value.setObjectName("cardValue")
        lay.addWidget(value)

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
            note = next((n for n in self.notes if n.get("id") == self.current_id), None)
            if note is None:
                return
            note.update({"text": text, "notify": notify, "due": due, "sent": False})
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

        self.brand_label = QLabel("◈  ATLAS")
        self.brand_label.setObjectName("brand")
        side.addWidget(self.brand_label)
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

        updateRequested = Signal()
        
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

        pages = [("Обзор", "⌂", general),
                 ("Хранилище", "▤", storage_page),
                 ("Настройки", "⚙", settings_page)]
        for index, (label, icon, page) in enumerate(pages):
            button = QPushButton(f"{icon}    {label}")
            button.setObjectName("navButton")
            button.setCheckable(True)
            button.clicked.connect(lambda checked=False, i=index: self.select_page(i))
            side.addWidget(button)
            self.nav_buttons.append(button)
            self._nav_meta.append((icon, label))
            self.pages.addWidget(page)


        side.addStretch()
        self.side_status = QLabel("●  ATLAS АКТИВЕН")
        self.side_status.setObjectName("sidebarStatus")
        side.addWidget(self.side_status)
        self.side_version = QLabel("DESKTOP · WINDOWS")
        self.side_version.setObjectName("eyebrow")
        side.addWidget(self.side_version)
        shell.addWidget(self.sidebar)

        # ---------------- Main content ----------------
        content = QWidget()
        content.setObjectName("mainContent")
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
                self.brand_label.setText("◈")
                self.subbrand_label.hide()
                self.nav_caption.hide()
                self.side_status.hide()
                self.side_version.hide()
                for index, button in enumerate(self.nav_buttons):
                    icon, label = self._nav_meta[index]
                    button.setText(icon)
                    button.setToolTip(label)
            else:
                self.brand_label.setText("◈  ATLAS")
                self.subbrand_label.show()
                self.nav_caption.show()
                self.side_status.show()
                self.side_version.show()
                for index, button in enumerate(self.nav_buttons):
                    icon, label = self._nav_meta[index]
                    button.setText(f"{icon}    {label}")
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

    def _on_color_changed(self, key, value):
        if key not in self.theme:
            return
        self.theme[key] = value
        if key == "accent" and str(self.theme.get("button_text", "auto")).lower() == "auto":
            row = self.color_rows.get("button_text")
            if row is not None:
                row.set_value("auto")
        self.summary_accent.setText(str(self.theme.get("accent", "")).upper())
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

    def select_page(self, index):
        self.pages.setCurrentIndex(index)
        for i, button in enumerate(self.nav_buttons):
            button.setChecked(i == index)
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
        self._wait_for_previous_instance()
        self.register_hotkey()

        self.tray = QSystemTrayIcon(make_icon(theme_of(self.config)["accent"]), app)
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

        self._wait_for_previous_instance()
        self.register_hotkey()
        self._update_thread = None
        self._update_worker = None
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

    def register_hotkey(self, attempt=0):
        try:
            ctypes.windll.user32.UnregisterHotKey(None, 1)
        except Exception:
            pass
        value = self.config.get("hotkey", "ctrl+space")
        try:
            mods, key = self.parse_hotkey(value)
            if ctypes.windll.user32.RegisterHotKey(None, 1, mods, key):
                if getattr(self, "tray", None) is not None:
                    self.tray.setToolTip("ATLAS · " + HotkeyCapture._format_value(value))
                log_error(f"Hotkey registered: {value}")
                return
            if ctypes.windll.user32.RegisterHotKey(None, 1, mods, key):
                self.tray.setToolTip("ATLAS · " + HotkeyCapture._format_value(value))
                log_error(f"Hotkey registered: {value}")
                return
            if attempt < 8:
                log_error(f"Hotkey busy, retry {attempt + 1}")
                QTimer.singleShot(400, lambda: self.register_hotkey(attempt + 1))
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
        if info.get("commit"):
            self.config["update_commit"] = info["commit"]
            save_config(self.config)
        dialog = UpdateDialog(info)
        dialog.show()
        dialog.raise_()
        dialog.activateWindow()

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
        apply_style(self.app, self._pending_theme)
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
        self.register_hotkey()

    def exit_app(self):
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
    """Derive every tint the stylesheet needs from the theme colours."""
    accent = _safe_color(theme.get("accent"))
    bg = _safe_color(theme.get("background"), "#07060B")
    surface = _safe_color(theme.get("surface"), "#141019")
    surface_alt = _safe_color(theme.get("surface_alt"), "#171320")
    sidebar = _safe_color(theme.get("sidebar"), "#100D18")
    border = _safe_color(theme.get("border"), "#2A2236")
    text = _safe_color(theme.get("text"), "#E9E4F0")
    muted = _safe_color(theme.get("text_muted"), "#948BA0")
    dim = _safe_color(theme.get("text_dim"), "#7C7288")
    white = QColor("#FFFFFF")
    black = QColor("#000000")
    raw_button_text = theme.get("button_text", "auto")
    if str(raw_button_text).lower() in ("auto", "", "none"):
        button_text = _contrast_text(accent)
    else:
        button_text = _safe_color(raw_button_text, "#FFFFFF").name()
    return {
        "accent": accent.name(),
        "button_text": button_text,
        "accent_hover": _mix(accent, white, 0.20).name(),
        "accent_press": _mix(accent, black, 0.20).name(),
        "accent_text": _mix(accent, white, 0.38).name(),
        "accent_soft": _mix(accent, surface, 0.84).name(),
        "accent_soft_hover": _mix(accent, surface, 0.72).name(),
        "accent_border": _mix(accent, bg, 0.58).name(),
        "accent_border_soft": _mix(accent, bg, 0.76).name(),
        "accent_dim": _mix(accent, bg, 0.30).name(),
        "accent_selection": _mix(accent, bg, 0.45).name(),
        "bg": bg.name(),
        "surface": surface.name(),
        "surface_alt": surface_alt.name(),
        "surface_hover": _mix(surface_alt, white, 0.06).name(),
        "sidebar": sidebar.name(),
        "border": border.name(),
        "border_soft": _mix(border, bg, 0.45).name(),
        "text": text.name(),
        "text_muted": muted.name(),
        "text_dim": dim.name(),
        "text_soft": _mix(text, bg, 0.35).name(),
        "font": str(theme.get("font_family", "Segoe UI")).replace("'", ""),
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
    QWidget { color: #E9E4F0; font-family: 'Segoe UI'; font-size: 10pt; }
    QDialog, QMainWindow { background: #07060B; }
    QWidget#mainContent { background: #07060B; }

    /* ---------- Sidebar ---------- */
    QFrame#sidebar { background: #100D18; border-right: 1px solid #241E31; }
    QLabel#brand { font-size: 23pt; font-weight: 900; letter-spacing: 2px; color: @ACCENT@; }
    QLabel#eyebrow { color: #7C7288; font-size: 8pt; font-weight: 700; letter-spacing: 1.6px; }
    QLabel#sidebarStatus { color: @ACCENT_TEXT@; background: @ACCENT_SOFT@; border: 1px solid @ACCENT_BORDER_SOFT@; border-radius: 9px; padding: 9px 10px; font-size: 8pt; font-weight: 700; }
    QPushButton#navButton { text-align: left; background: transparent; border: 1px solid transparent; border-left: 3px solid transparent; color: #B3A9BE; padding: 12px 13px; font-weight: 600; border-radius: 8px; }
    QPushButton#navButton:hover { background: #191320; border-color: #2C2438; color: #F1EAF6; }
    QPushButton#navButton:checked { background: @ACCENT_SOFT@; border: 1px solid @ACCENT_BORDER_SOFT@; border-left: 3px solid @ACCENT_DIM@; color: @ACCENT_TEXT@; }

    /* ---------- Typography ---------- */
    QLabel#heading { font-size: 24pt; font-weight: 700; color: #F5F1F8; }
    QLabel#sectionTitle { color: #F0EAF5; font-size: 12pt; font-weight: 700; }
    QLabel#muted { color: #948BA0; }
    QLabel#hint { color: #9E94AA; font-size: 9pt; }
    QLabel#statusPill { color: #A9A1B4; background: #14111C; border: 1px solid #2A2336; border-radius: 11px; padding: 6px 11px; font-size: 8pt; font-weight: 600; }
    QLabel#pill { background: @ACCENT_SOFT@; border: 1px solid @ACCENT_BORDER@; border-radius: 10px; padding: 7px 12px; color: @ACCENT_TEXT@; font-weight: 700; }
    QLabel#pathBox { background: #0B0910; border: 1px solid #2C2438; border-radius: 9px; padding: 12px; color: #B6ACC2; }

    /* ---------- Balance block ---------- */
    QFrame#balanceCard { background: qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 #1B1424, stop:1 #100D17); border: 1px solid #2E2439; border-radius: 16px; }
    QLabel#balanceValue { color: @ACCENT@; font-size: 30pt; font-weight: 800; letter-spacing: 0.5px; }
    QLabel#statValue { color: #CFC7D9; font-size: 13pt; font-weight: 700; }
    QFrame#vDivider { background: #2A2236; border: none; }

    /* ---------- Cards ---------- */
    QFrame#sectionCard { background: qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 #171320, stop:1 #0F0C15); border: 1px solid #2A2236; border-radius: 14px; }
    QFrame#sectionCard:hover { background: qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 #221A2A, stop:1 #141019); border: 1px solid @ACCENT_BORDER@; }
    QLabel#cardIcon { background: @ACCENT_SOFT@; border: 1px solid @ACCENT_BORDER@; border-radius: 11px; color: @ACCENT_TEXT@; font-size: 15pt; }
    QLabel#cardTitle { color: #F2ECF7; font-size: 12pt; font-weight: 700; }
    QLabel#cardValue { color: @ACCENT_TEXT@; font-size: 9pt; font-weight: 700; letter-spacing: 0.4px; }
    QLabel#cardBadge { color: #8FC9A4; background: #14201A; border: 1px solid #274434; border-radius: 8px; padding: 3px 8px; font-size: 7pt; font-weight: 700; }
    QLabel#cardBadgeOff { color: #8C8398; background: #17141D; border: 1px solid #2C2438; border-radius: 8px; padding: 3px 8px; font-size: 7pt; font-weight: 700; }

    /* ---------- Surfaces ---------- */
    QFrame#surfaceCard { background: qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 #141019, stop:1 #0E0C14); border: 1px solid #2A2236; border-radius: 14px; }
    QFrame#dropFrame { background: #0E0C14; border: 1px dashed @ACCENT_BORDER@; border-radius: 16px; }
    QFrame#dropFrame[active="true"] { background: @ACCENT_SOFT@; border: 1px solid @ACCENT@; }
    QLabel#dropSymbol { color: @ACCENT@; font-size: 29pt; font-weight: 300; }
    QLabel#dropTitle { font-size: 12pt; font-weight: 600; }

    /* ---------- Toast ---------- */
    QFrame#toast { background: #16121D; border: 1px solid #2E2439; border-radius: 12px; }
    QLabel#toastDot { background: #4CAF50; border-radius: 5px; }
    QLabel#toastText { color: #DCD5E5; font-size: 9pt; font-weight: 600; }

    /* ---------- Controls ---------- */
    QPushButton { background: #171320; border: 1px solid #2E2439; border-radius: 9px; padding: 10px 15px; color: #E4DDEC; }
    QPushButton:hover { background: #221A2A; border-color: @ACCENT_BORDER@; }
    QPushButton#primary { background: @ACCENT@; border: 1px solid @ACCENT_HOVER@; color: @BUTTON_TEXT@; font-weight: 800; padding: 12px 19px; }
    QPushButton#primary:hover { background: @ACCENT_HOVER@; }
    QPushButton#primary:pressed { background: @ACCENT_PRESS@; }
    QPushButton#secondary { background: @ACCENT_SOFT@; border: 1px solid @ACCENT_BORDER@; color: @ACCENT_TEXT@; font-weight: 700; }
    QPushButton#secondary:hover { background: @ACCENT_SOFT_HOVER@; border-color: @ACCENT@; }
    QPushButton#subtle, QPushButton#textButton { background: transparent; border: 1px solid transparent; color: #A096AC; }
    QPushButton#subtle:hover, QPushButton#textButton:hover { color: @ACCENT_TEXT@; background: @ACCENT_SOFT@; }

    QLineEdit, QComboBox, QSpinBox { background: #0B0910; border: 1px solid #2E2439; border-radius: 9px; padding: 10px 12px; selection-background-color: @ACCENT_SELECTION@; }
    QLineEdit:focus, QComboBox:focus, QSpinBox:focus { border: 1px solid @ACCENT@; background: #150F19; }
    QLineEdit#hotkeyInput { background: #0B0910; border: 1px solid @ACCENT_BORDER@; color: @ACCENT_TEXT@; font-size: 13pt; font-weight: 800; padding: 14px; selection-background-color: @ACCENT_SELECTION@; }
    QLineEdit#hotkeyInput:focus { border: 1px solid @ACCENT@; background: @ACCENT_SOFT@; }
    QComboBox QAbstractItemView { background: #15111C; selection-background-color: @ACCENT_SOFT_HOVER@; }

    QListWidget { background: #0B0910; border: 1px solid #2C2438; border-radius: 10px; padding: 8px; }
    QListWidget::item { background: #15111C; border: 1px solid #2A2236; border-radius: 8px; padding: 10px; margin: 3px; }
    QListWidget::item:selected { border: 1px solid @ACCENT_DIM@; background: @ACCENT_SOFT@; }

    QProgressBar { background: #100D18; border: 1px solid #2E2439; border-radius: 6px; height: 8px; }
    QProgressBar::chunk { background: @ACCENT@; border-radius: 6px; }
    QMenu { background: #15111C; border: 1px solid #2E2439; padding: 6px; }
    QMenu::item { padding: 8px 25px; border-radius: 5px; }
    QMenu::item:selected { background: @ACCENT_SOFT@; color: @ACCENT_TEXT@; }
    QMessageBox { background: #0E0C14; }
    QScrollBar:vertical { background: #0B0910; width: 10px; margin: 2px; }
    QScrollBar::handle:vertical { background: #3B3147; border-radius: 4px; min-height: 24px; }
    QScrollBar::handle:vertical:hover { background: @ACCENT_DIM@; }

    /* ---------- Theme editor ---------- */
    QScrollArea#themeScroll { background: transparent; border: none; }
    QScrollArea#themeScroll > QWidget > QWidget { background: transparent; }
    QFrame#themeRow { background: @SURFACE_ALT@; border: 1px solid @BORDER@; border-radius: 9px; }
    QLabel#rowLabel { color: @TEXT@; font-weight: 600; }
    QLabel#rowHex { color: @TEXT_MUTED@; font-size: 9pt; font-family: 'Consolas'; }
    QPushButton#swatchButton { border: 1px solid @BORDER@; border-radius: 6px; padding: 0; }
    QPushButton#autoButton { background: transparent; border: 1px solid @BORDER@; border-radius: 6px; padding: 3px 8px; color: @TEXT_MUTED@; font-size: 7pt; font-weight: 700; }
    QPushButton#autoButton:hover { color: @ACCENT_TEXT@; border-color: @ACCENT_BORDER@; }
    QFrame#inlinePicker { background: @SURFACE@; border: 1px solid @ACCENT_BORDER@; border-radius: 10px; }
    QFrame#linkPanel { background: @ACCENT_SOFT@; border: 1px solid @ACCENT_BORDER@; border-radius: 10px; }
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
