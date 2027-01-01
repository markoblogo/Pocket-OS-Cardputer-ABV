#!/usr/bin/env python3
"""Local-only browser UI for ABVx Mac Companion."""

import argparse
import contextlib
import glob
import io
import json
import os
import secrets
import signal
import sys
import datetime
import shlex
import subprocess
import tempfile
import threading
import urllib.error
import urllib.parse
import urllib.request
import webbrowser
from collections import deque
from functools import partial
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import abvx_companion as core
import voice_companion
from plaud_routes import PlaudRoutes
import firmware_versions as versions
import wifi_sync
import wifi_books
import wifi_visual
import time
from needle_intent_adapter import build_intent_adapter

PROJECT_ROOT = Path(os.environ.get("ABVX_PROJECT_ROOT", Path(__file__).resolve().parent.parent)).expanduser().resolve()
UI_FILE = Path(__file__).resolve().parent / "companion_ui" / "index.html"
IDF_EXPORT = Path(os.environ.get(
    "ABVX_IDF_EXPORT", next((f for f in sorted((Path.home()/"esp").glob("esp-idf-v5.4.*/export.sh"), reverse=True)
                             if f.is_file()), Path.home()/"esp/esp-idf-v5.4.4/export.sh")
)).expanduser()
BACKUP_ROOT = Path(os.environ.get("ABVX_BACKUP_ROOT", Path.home() / "ABVxCompanionBackup")).expanduser()
BACKUP_STATE = BACKUP_ROOT / ".state" / "sync-status.json"
BACKUP_TRACKS = BACKUP_ROOT / "Tracks"
BACKUP_NOTES = BACKUP_ROOT / "Notes"
BACKUP_VOICE = BACKUP_ROOT / "Voice"
TRACKS = "tracks"
NOTES = "notes"
VOICE = "voice"
MAX_IMPORT_BYTES = 128 * 1024 * 1024
MAX_JOB_OUTPUT = 24000
IMPORT_EXTENSIONS = {"book": {".txt", ".epub", ".fb2"}, "music": {".mp3"}}
SYNC_KEYS = (TRACKS, NOTES, VOICE)
IMPORT_LOCK = threading.Lock()
SD_OVERRIDE = None
INTENT_ADAPTER = build_intent_adapter(os.environ.get("ABVX_INTENT_ADAPTER", "rule_based"))
LOCAL_MODEL_URL = os.environ.get("CARDPUTER_LOCAL_MODEL_URL", "http://127.0.0.1:8766").rstrip("/")
PLAUD = PlaudRoutes(PROJECT_ROOT, BACKUP_ROOT)


def now_stamp():
    return datetime.datetime.utcnow().replace(microsecond=0).isoformat() + "Z"


def ensure_backup_catalog():
    for path in (BACKUP_TRACKS, BACKUP_NOTES, BACKUP_VOICE, BACKUP_STATE.parent):
        path.mkdir(parents=True, exist_ok=True)


def default_sync_state():
    return {key: {"state": "IDLE", "last_sync": None, "last_file": "", "last_error": ""}
            for key in SYNC_KEYS}


def load_sync_state():
    if not BACKUP_STATE.is_file():
        return default_sync_state()
    try:
        data = json.loads(BACKUP_STATE.read_text(encoding="utf-8"))
    except Exception:
        return default_sync_state()
    result = default_sync_state()
    for key in SYNC_KEYS:
        value = data.get(key) if isinstance(data, dict) else None
        if isinstance(value, dict):
            for field in result[key]:
                result[key][field] = value.get(field, result[key][field])
    return result


def save_sync_state(state):
    data = json.dumps(state, ensure_ascii=False, indent=2)
    core.atomic_replace_text(BACKUP_STATE, data)


class AppState:
    def __init__(self):
        self.token = secrets.token_urlsafe(24)
        self.lock = threading.Lock()
        self.wifi_lock = threading.Lock()
        self.wifi_preview = None
        self.wifi_timer = None
        self.job_name = ""
        self.job_state = "IDLE"
        self.job_returncode = None
        self.job_output = deque(maxlen=240)
        self.job_queue = deque(maxlen=10)
        self.sync = load_sync_state()
        self.pending_intent = None

    def snapshot(self):
        with self.lock:
            return {
                "name": self.job_name,
                "state": self.job_state,
                "returncode": self.job_returncode,
                "output": "".join(self.job_output)[-MAX_JOB_OUTPUT:],
                "queue": list(self.job_queue),
                "sync": {k: v.copy() for k, v in self.sync.items()},
                "pending_intent": dict(self.pending_intent) if isinstance(self.pending_intent, dict) else None,
            }

    def set_pending_intent(self, pending):
        with self.lock:
            self.pending_intent = dict(pending) if isinstance(pending, dict) else None

    def clear_pending_intent(self):
        with self.lock:
            self.pending_intent = None

    def set_sync(self, key, state, *, last_file="", last_error="", done=False):
        if key not in SYNC_KEYS:
            return
        with self.lock:
            entry = self.sync.setdefault(key, {"state": "IDLE", "last_sync": None, "last_file": "", "last_error": ""})
            normalized_state = str(state).strip().upper()
            if normalized_state in ("DONE", "FAILED", "PENDING", "IDLE"):
                entry["state"] = normalized_state
            else:
                entry["state"] = state
            if last_file:
                entry["last_file"] = last_file
            if normalized_state == "FAILED":
                entry["last_error"] = "operation failed"
                if last_error:
                    entry["last_error"] = last_error
            elif last_error:
                entry["last_error"] = last_error
            elif normalized_state in ("DONE", "IDLE"):
                entry["last_error"] = ""
            if done:
                entry["last_sync"] = now_stamp()
            save_sync_state(self.sync)

    def set_sync_fail(self, key, *, last_file="", last_error=""):
        self.set_sync(key, "FAILED", last_file=last_file, done=True, last_error=last_error)

    def set_sync_pending(self, key, *, last_file=""):
        self.set_sync(key, "PENDING", last_file=last_file, done=False, last_error="")

    def set_sync_done(self, key, *, last_file="", last_error=""):
        self.set_sync(key, "DONE", last_file=last_file, done=True, last_error=last_error)

    def start(self, name, command):
        with self.lock:
            if IMPORT_LOCK.locked():
                raise RuntimeError("Wait for the active file transfer")
            if self.job_state == "RUNNING":
                raise RuntimeError(f"{self.job_name} is already running")
            self.job_name, self.job_state, self.job_returncode = name, "RUNNING", None
            self.job_output.clear()
            self.job_output.append(f"{name} started\n")
            self.job_queue.append({
                "name": name,
                "state": "RUNNING",
                "returncode": None
            })
        threading.Thread(target=self._run, args=(command,), daemon=True).start()

    def forget_wifi(self, token):
        with self.wifi_lock:
            if self.wifi_preview and self.wifi_preview[0] == token:
                self.wifi_preview = None
                self.wifi_timer.cancel()

    def preview_wifi(self, payload):
        with self.wifi_lock:
            if self.wifi_timer:
                self.wifi_timer.cancel()
            self.wifi_preview = None
            if not IMPORT_LOCK.acquire(blocking=False):
                raise RuntimeError("Wait for the active transfer")
            try:
                if self.snapshot()["state"] == "RUNNING":
                    raise RuntimeError("Wait for the current job")
                section = payload.pop('section', 'sync')
                if section not in ('sync','books','music','video','gallery'):
                    raise ValueError('Unknown Wi-Fi section')
                tracks = payload.pop('tracks', None) if section == 'music' else None
                save = payload.get('mode') == 'remember'
                link = wifi_sync.connection({**payload, 'mode':'home'} if save else payload)
                if section != 'sync':
                    with wifi_books.batch(link):
                        plan = (wifi_visual.preview(link, section) if section in wifi_visual.EXT else
                                wifi_books.preview_music(link, core.local_root(), tracks)
                                if section == 'music' else wifi_books.preview(link, core.local_root()))
                else:
                    plan, _, _ = wifi_sync.inspect(link, core.local_root(), BACKUP_ROOT)
                pairing_unavailable = False
                if save:
                    try:
                        wifi_sync.remember(link)
                    except urllib.error.HTTPError as error:
                        # Early OTA1 supports PIN-authenticated updates but has no /pair.
                        if error.code != 404:
                            raise
                        pairing_unavailable = True
            except urllib.error.HTTPError as error:
                if error.code == 404:
                    path = urllib.parse.urlsplit(error.url or '').path
                    label = {'/api/status': 'Device status', '/api/voice/list': 'Voice inventory',
                             '/api/list': 'Notes list', '/api/download': 'Note download'}.get(path, 'Transfer')
                    raise RuntimeError(f'{label} unavailable (404). Reopen Transfer and retry Preview.') from None
                raise RuntimeError(wifi_sync.http_error(error.code)) from None
            except OSError:
                raise RuntimeError("Transfer interrupted. Check ADV and preview again.") from None
            finally:
                IMPORT_LOCK.release()
            # A fresh handle binds even identical inventories to one reviewed connection.
            token = secrets.token_urlsafe(24)
            self.wifi_preview = (token, time.monotonic()+300, link, plan)
            self.wifi_timer = threading.Timer(300, self.forget_wifi, args=(token,))
            self.wifi_timer.daemon = True
            self.wifi_timer.start()
            return {**plan, "id": token, **({"pairingUnavailable": True} if pairing_unavailable else {})}

    def start_wifi(self, payload, ota):
        with self.wifi_lock:
            preview = self.wifi_preview
            if (not preview or preview[0] != payload.get("id") or time.monotonic() >= preview[1]
                    or payload.get("confirm") is not True):
                raise RuntimeError("Preview ADV and confirm first")
            _, _, link, plan = preview
            if 'visual' in plan or 'books' in plan or 'music' in plan:
                actions = payload.get('actions')
                allowed = {item['id'] for item in plan.get('visual', plan.get('music', plan.get('books')))}
                if (ota or set(payload) != {'id', 'confirm', 'actions'} or not isinstance(actions, list)
                        or not actions or any(not isinstance(a,str) or a not in allowed for a in actions)
                        or len(actions) != len(set(actions))):
                    raise RuntimeError("Select items from the preview")
                job = (partial(wifi_visual.apply, link, plan, actions) if "visual" in plan else
                       partial(wifi_books.apply, link, core.local_root(), plan, actions))
                self.start("WI-FI", job)
            elif ota:
                if set(payload) != {"id", "confirm", "version", "sha256"} or PLAUD.busy():
                    raise RuntimeError("Select a tested version and finish any capture")
                image = wifi_sync.ota_image(payload["version"], payload["sha256"])
                self.start("WI-FI OTA", partial(wifi_sync.stage, link, BACKUP_ROOT, plan["device"], image))
            else:
                actions = payload.get("actions")
                if (set(payload) != {"id", "confirm", "actions"} or not isinstance(actions, list)
                        or not actions or any(action not in wifi_sync.ACTIONS for action in actions)):
                    raise RuntimeError("Select actions first")
                self.start("WI-FI", partial(wifi_sync.apply, link, core.local_root(), BACKUP_ROOT, plan["id"], actions))
            self.wifi_preview = None
            self.wifi_timer.cancel()

    def _report(self, message):
        with self.lock:
            self.job_output.append(message + "\n")

    def _run(self, command):
        returncode = -1
        try:
            if callable(command):
                with core.storage_lock():
                    command(report=self._report)
                returncode = 0
            else:
                process = subprocess.Popen(command, cwd=Path(__file__).parent if self.job_name == "VIRTUAL SD" else PROJECT_ROOT,
                                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1)
                if process.stdout:
                    for line in process.stdout:
                        self._report(line.rstrip("\n"))
                returncode = process.wait()
        except urllib.error.HTTPError as exc:
            self._report(wifi_sync.http_error(exc.code))
        except Exception as exc:
            if callable(command) and type(exc) not in (RuntimeError, ValueError):
                self._report("Transfer interrupted. Check ADV and preview again.")
            else:
                self._report(f"ERROR: {exc}")
        with self.lock:
            self.job_returncode = returncode
            self.job_state = "DONE" if returncode == 0 else "FAILED"
            if self.job_queue:
                self.job_queue[-1]["state"] = self.job_state
                self.job_queue[-1]["returncode"] = returncode
            self.job_output.append(f"{self.job_name} {self.job_state.lower()} ({returncode})\n")


STATE = AppState()


def refreshing_card():
    job = STATE.snapshot()
    return job['state'] == 'RUNNING' and job['name'] == 'VIRTUAL SD'


PLAUD.refreshing = refreshing_card


def usb_ports():
    return sorted(set(glob.glob("/dev/cu.usbmodem*") + glob.glob("/dev/cu.usbserial*")))


def safe_filename(name):
    candidate = Path(name).name
    if not candidate or candidate in {".", ".."}:
        raise RuntimeError("filename is empty")
    if any(ch in candidate for ch in "\\/"):
        raise RuntimeError("invalid filename")
    if candidate.startswith("."):
        raise RuntimeError("dotfile is not supported")
    if len(candidate) > 120:
        raise RuntimeError("filename is too long")
    return candidate



def validate_import_request(kind, filename):
    if kind not in IMPORT_EXTENSIONS:
        raise RuntimeError("unsupported import type")
    safe = safe_filename(filename)
    ext = Path(safe).suffix.lower()
    if ext not in IMPORT_EXTENSIONS[kind]:
        allowed = ", ".join(sorted(IMPORT_EXTENSIONS[kind]))
        raise RuntimeError(f"unsupported extension: {ext} (expected: {allowed})")
    return safe

def validate_payload_json(payload):
    if not isinstance(payload, dict):
        raise RuntimeError("invalid JSON payload")
    return payload


def local_model_health():
    try:
        with urllib.request.urlopen(f"{LOCAL_MODEL_URL}/health", timeout=0.5) as response:
            payload = json.loads(response.read().decode())
        return payload if isinstance(payload, dict) else {"ok": False, "error": "invalid health response"}
    except Exception as exc:
        return {"ok": False, "model": "occ-ai/OCC-RAG-0.6B", "device": "unavailable", "error": str(exc)}


def local_model_answer(payload):
    if not isinstance(payload, dict):
        raise RuntimeError("invalid local model payload")
    question = payload.get("question")
    context = payload.get("context", [])
    if not isinstance(question, str) or not question.strip():
        raise RuntimeError("question is required")
    if not isinstance(context, list) or len(context) > 12:
        raise RuntimeError("context must contain 0-12 explicit items")
    body = json.dumps({**payload, "project": "cardputer"}).encode()
    try:
        request = urllib.request.Request(
            f"{LOCAL_MODEL_URL}/v1/answer", data=body,
            headers={"Content-Type": "application/json"}, method="POST"
        )
        with urllib.request.urlopen(request, timeout=45) as response:
            result = json.loads(response.read().decode())
    except Exception as exc:
        raise RuntimeError(f"local model unavailable: {exc}") from exc
    if not isinstance(result, dict) or not result.get("ok"):
        raise RuntimeError("local model rejected request")
    evidence = result.get("evidence", {})
    if evidence.get("context_mode") != "explicit_only" or evidence.get("live_proof") is not False:
        raise RuntimeError("local model receipt violated explicit-context/read-only contract")
    return result


def device_status():
    result = {"sd": {"ready": False, "path": "", "error": "not detected"},
              "usb_ports": usb_ports(), "idf_ready": IDF_EXPORT.is_file(),
              "firmware": {"ready": False, "path": "", "size": 0},
              "job": STATE.snapshot()}
    result["intent_adapter"] = INTENT_ADAPTER.descriptor()
    result["local_model"] = local_model_health()
    result["backup"] = {
        "ready": BACKUP_ROOT.is_dir(),
        "path": str(BACKUP_ROOT),
        "tracks": len([path for path in BACKUP_TRACKS.iterdir() if path.is_file() and not path.name.startswith(".")]) if BACKUP_TRACKS.is_dir() else 0,
        "notes": len([path for path in BACKUP_NOTES.iterdir() if path.is_file() and not path.name.startswith(".")]) if BACKUP_NOTES.is_dir() else 0,
        "voice": len([path for path in BACKUP_VOICE.iterdir() if path.is_file() and not path.name.startswith(".")]) if BACKUP_VOICE.is_dir() else 0,
    }
    with STATE.lock:
        result["sync"] = dict(STATE.sync)
    firmware = PROJECT_ROOT / "build/cardputer-abvx-minimal.bin"
    if firmware.is_file():
        result["firmware"] = {"ready": True, "path": str(firmware), "size": firmware.stat().st_size}
    try:
        sd = core.resolve_sd(SD_OVERRIDE)
        usage = os.statvfs(sd)
        total, free = usage.f_blocks * usage.f_frsize, usage.f_bavail * usage.f_frsize
        activities_count = len(core.visible_files(sd / "activities", ".json")) + \
                          len(core.visible_files(sd / "activities", ".txt")) + \
                          len(core.visible_files(sd / "activities", ".gpx"))
        result["sd"] = {"ready": True, "path": str(sd), "total": total,
                        "used": total - free, "free": free,
                        "music": len(core.visible_files(sd / "music", ".mp3")),
                        "books": len(core.visible_files(sd / "books", ".txt")),
                        "notes": len(core.visible_files(sd / "notes", ".txt")),
                        "activities": activities_count,
                        "error": ""}
    except Exception as exc:
        result["sd"]["error"] = str(exc)
    if IMPORT_LOCK.locked():
        result["job"] = {**result["job"], "name": "FILE TRANSFER", "state": "RUNNING", "returncode": None}
    if PLAUD.busy():
        result["job"] = {**result["job"], "name": "PLAUD LINK CAPTURE", "state": "RUNNING", "returncode": None}
    job_running = result["job"]["state"] == "RUNNING"
    result["project_ready"] = (PROJECT_ROOT / "CMakeLists.txt").is_file() and (PROJECT_ROOT / "main/main.cpp").is_file()
    result["ready_build"] = IDF_EXPORT.is_file() and result["project_ready"] and not job_running
    result["versions"] = versions.versions()
    result["can_test"] = bool(PLAUD.library)
    result["ready_flash"] = bool(result["usb_ports"]) and result["ready_build"] and any(
        item["tested"] for item in result["versions"])
    result["ready_import"] = result["sd"]["ready"] and not job_running
    return result


def pipeline_command(section):
    sd = core.resolve_sd(SD_OVERRIDE)
    script = PROJECT_ROOT / "tools" / "cardputer_local_pipeline.py"
    return [sys.executable, str(script), f"sync-{section}", "--deploy", "--sd", str(sd)]


def time_sync_command(url="http://192.168.4.1"):
    script = PROJECT_ROOT / "tools" / "abvx_companion.py"
    return [sys.executable, str(script), "sync-time", "--url", url]


def voice_command(action):
    return [sys.executable, str(Path(__file__).with_name("voice_companion.py")), action, "--destination", str(BACKUP_VOICE)]


def idf_command(action, port=None, key=None):
    script = str(Path(__file__).with_name("firmware_versions.py"))
    args = ["python", "-u", script]
    if action == "flash":
        if versions.require_tested(key).get("ota"):
            raise ValueError("Use Wi-Fi update for this build")
        args.extend(["flash", key, port])
    elif action != "build":
        raise ValueError("Invalid firmware action")
    command = 'export PATH=' + shlex.quote(str(Path(sys.executable).parent)) + ':"$PATH"; '
    command += "source " + shlex.quote(str(IDF_EXPORT)) + " >/dev/null && "
    return ["/bin/zsh", "-c", command + "exec " + shlex.join(args)]


class Handler(BaseHTTPRequestHandler):
    server_version = "ABVxCompanion/0.1"

    def _headers(self, content_type):
        self.send_header("Content-Type", content_type)
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy", "default-src 'self'; style-src 'self' 'unsafe-inline'; script-src 'self' 'unsafe-inline'; connect-src 'self' blob:; img-src 'self' data: blob:; media-src 'self' blob:")

    def _host_ok(self):
        return self.headers.get("Host", "").split(":", 1)[0] in ("127.0.0.1", "localhost")

    def _json(self, status, payload):
        body = json.dumps(payload, ensure_ascii=False).encode()
        self.send_response(status)
        self._headers("application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _error(self, status, message):
        self._json(status, {"ok": False, "error": str(message)})

    def _read_json(self):
        length = int(self.headers.get("Content-Length", "0"))
        if length < 0 or length > 4096:
            raise RuntimeError("request body too large")
        raw = self.rfile.read(length) if length else b"{}"
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            raise RuntimeError("invalid JSON body")

    def do_GET(self):
        if not self._host_ok():
            self._error(403, "invalid host")
            return
        path = urllib.parse.urlsplit(self.path).path
        try:
            if PLAUD.get(self, path, STATE.token):
                return
            if path == "/":
                body = UI_FILE.read_text(encoding="utf-8").replace("__ABVX_TOKEN__", STATE.token).encode()
                self.send_response(200)
                self._headers("text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            elif path == "/api/status":
                self._json(200, {"ok": True, **device_status()})
            elif path == "/api/job":
                self._json(200, {"ok": True, **STATE.snapshot()})
            elif path == "/api/activities":
                sd = core.resolve_sd(SD_OVERRIDE)
                items = core.list_activities(sd)
                self._json(200, {"ok": True, "count": len(items), "items": items})
            elif path == "/api/activity":
                query = urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query)
                activity_id = query.get("id", [""])[0]
                if not activity_id:
                    self._error(400, "missing id")
                    return
                sd = core.resolve_sd(SD_OVERRIDE)
                path_entry = core.read_activity_file(sd, activity_id)
                payload = path_entry.read_text(encoding="utf-8", errors="replace")
                self._json(200, {"ok": True,
                                "id": activity_id,
                                "name": path_entry.name,
                                "size": path_entry.stat().st_size,
                                "content": payload})
            elif path == "/favicon.ico":
                self.send_response(204)
                self.end_headers()
            else:
                self._error(404, "not found")
        except Exception as exc:
            self._error(400, str(exc))

    def do_POST(self):
        if not self._host_ok() or not secrets.compare_digest(self.headers.get("X-ABVX-Token", ""), STATE.token):
            self._error(403, "forbidden")
            return
        route = urllib.parse.urlsplit(self.path)
        try:
            if PLAUD.post(self, route.path):
                return
            if route.path == "/api/intent/resolve":
                status = device_status()
                payload = validate_payload_json(self._read_json())
                resolved = INTENT_ADAPTER.resolve(payload, status)
                execution = None
                if resolved["status"] == "ok" and not resolved["requires_confirmation"]:
                    execution = self._execute_confirmed_intent(resolved["intent"], resolved["arguments"])
                    STATE.clear_pending_intent()
                elif resolved["status"] == "ok":
                    STATE.set_pending_intent(resolved)
                else:
                    STATE.clear_pending_intent()
                self._json(200, {
                    "ok": True,
                    "adapter": INTENT_ADAPTER.name,
                    "resolved": resolved,
                    "execution": execution,
                    "pending_intent": STATE.snapshot()["pending_intent"],
                })
            elif route.path == "/api/intent/cancel":
                STATE.clear_pending_intent()
                self._json(200, {"ok": True, "message": "Pending intent cleared"})
            elif route.path == "/api/local-model/answer":
                self._json(200, {"ok": True, "result": local_model_answer(validate_payload_json(self._read_json()))})
            elif route.path == "/api/intent/confirm":
                payload = validate_payload_json(self._read_json())
                pending = STATE.snapshot().get("pending_intent")
                if not pending:
                    raise RuntimeError("no pending intent")
                if payload.get("confirm") is not True:
                    raise RuntimeError("intent confirmation required")
                result = self._execute_confirmed_intent(pending["intent"], pending["arguments"])
                STATE.clear_pending_intent()
                self._json(200, {"ok": True, "result": result})
            elif route.path == "/api/import":
                self._import_file(urllib.parse.parse_qs(route.query))
            elif route.path == "/api/video-library":
                from prepare_video import library
                payload = validate_payload_json(self._read_json())
                if not IMPORT_LOCK.acquire(blocking=False):
                    raise RuntimeError("Wait for the active file transfer")
                try:
                    if STATE.snapshot()["state"] == "RUNNING":
                        raise RuntimeError("Wait for the active operation")
                    groups = library(core.local_root(), payload)
                finally:
                    IMPORT_LOCK.release()
                self._json(200, {"ok": True, "groups": groups})
            elif route.path == "/api/wifi/discover":
                if self._read_json() != {}:
                    raise RuntimeError("Unexpected discovery options")
                self._json(200, {"ok": True, "devices": wifi_sync.discover(), "saved": bool(wifi_sync.saved_pair())})
            elif route.path == "/api/wifi/unpair":
                if self._read_json() != {}:
                    raise RuntimeError("Unexpected pairing options")
                with STATE.wifi_lock:
                    STATE.wifi_preview = None
                    wifi_sync.PAIR_FILE.unlink(missing_ok=True)
                self._json(200, {"ok": True})
            elif route.path == "/api/wifi/link":
                if self._read_json() != {}:
                    raise RuntimeError("Use Preview for HOME")
                self._json(200, {"ok": True, "link": wifi_sync.Transfer().probe()})
            elif route.path == "/api/wifi/music":
                if self._read_json() != {}:
                    raise RuntimeError("Use the configured Music Source")
                self._json(200, {"ok": True, "tracks": wifi_books.music_list(core.local_root())})
            elif route.path == "/api/wifi/preview":
                plan = STATE.preview_wifi(validate_payload_json(self._read_json()))
                self._json(200, {"ok": True, "plan": plan})
            elif route.path == "/api/wifi/forget":
                STATE.forget_wifi(validate_payload_json(self._read_json()).get("id"))
                self._json(200, {"ok": True})
            elif route.path in ("/api/wifi/apply", "/api/wifi/ota"):
                STATE.start_wifi(validate_payload_json(self._read_json()), route.path == "/api/wifi/ota")
                self._json(202, {"ok": True})
            elif route.path == "/api/virtual-sd":
                if self._read_json() or not PLAUD.library:
                    raise RuntimeError("Install the local media profile first")
                with PLAUD.process_lock:
                    if PLAUD.process and PLAUD.process.poll() is None:
                        raise RuntimeError("Stop the emulator before updating its SD")
                    STATE.start("VIRTUAL SD", [sys.executable, "-u",
                        str(Path(__file__).parent/"emulator/prepare_media.py"), "--refresh",
                        "--fat-runtime", str(PLAUD.runtime/"fat-runtime")])
                self._json(202, {"ok": True})
            elif route.path == "/api/gallery-folder":
                if self._read_json():
                    raise ValueError("Gallery uses a fixed local folder")
                import prepare_gallery
                folder = core.local_root() / prepare_gallery.SOURCE
                if folder.is_symlink():
                    raise ValueError("Invalid gallery folder")
                folder.mkdir(parents=True, exist_ok=True)
                subprocess.run(["/usr/bin/open", str(folder)], check=True)
                self._json(200, {"ok": True})
            elif route.path == "/api/sync-gallery":
                if self._read_json():
                    raise ValueError("Select the connected SD")
                sd = core.resolve_sd(SD_OVERRIDE)
                STATE.start("SYNC GALLERY", [sys.executable, str(Path(__file__).with_name("prepare_gallery.py")), "--sd", str(sd)])
                self._json(202, {"ok": True, "message": "Preparing gallery for SD"})
            elif route.path == "/api/sync-video":
                sd = core.resolve_sd(SD_OVERRIDE)
                STATE.start("SYNC VIDEO", [sys.executable, str(Path(__file__).with_name("prepare_video.py")), "--sd", str(sd)])
                self._json(202, {"ok": True, "message": "Preparing videos for SD"})
            elif route.path == "/api/sync-notes":
                payload = validate_payload_json(self._read_json())
                self._sync_notes(delete_after=bool(payload.get("delete_after", False)))
            elif route.path == "/api/sync-voice":
                payload = validate_payload_json(self._read_json())
                result = self._sync_voice(delete_after=payload.get("delete_after", False))
                self._json(202, {"ok": True, **result})
            elif route.path == "/api/transcribe-voice":
                STATE.start("TRANSCRIBE VOICE", voice_command("transcribe"))
                self._json(202, {"ok": True, "message": "Local transcription started; see job output"})
            elif route.path == "/api/time-sync":
                payload = validate_payload_json(self._read_json())
                if "url" in payload and not isinstance(payload["url"], str):
                    raise RuntimeError("invalid URL type")
                output = io.StringIO()
                with contextlib.redirect_stdout(output):
                    core.sync_time(payload.get("url", "http://192.168.4.1"))
                self._json(200, {"ok": True, "message": output.getvalue().strip() or "Time synchronized"})
            elif route.path == "/api/firmware/test":
                key = validate_payload_json(self._read_json()).get("id")
                if not key or STATE.snapshot()["state"]=="RUNNING":
                    raise RuntimeError("Select a build and wait for the active job")
                self._json(202, {"ok": True, **PLAUD.start_cardputer(key)})
            elif route.path == "/api/firmware/accept":
                key = validate_payload_json(self._read_json()).get("id")
                PLAUD.accept_candidate(key)
                self._json(200, {"ok": True})
            elif route.path == "/api/build":
                if not (PROJECT_ROOT / "main/main.cpp").is_file():
                    raise RuntimeError("Firmware build requires the full Pocket OS checkout")
                if not IDF_EXPORT.is_file():
                    raise RuntimeError(f"ESP-IDF export not found: {IDF_EXPORT}")
                STATE.start("BUILD", idf_command("build"))
                self._json(202, {"ok": True, "message": "Build started"})
            elif route.path == "/api/flash":
                if not (PROJECT_ROOT / "main/main.cpp").is_file():
                    raise RuntimeError("Firmware flash requires the full Pocket OS checkout")
                payload = validate_payload_json(self._read_json())
                if payload.get("port") not in usb_ports():
                    raise RuntimeError("selected USB port is not available")
                port = payload.get("port", "")
                if payload.get("confirm") is not True:
                    raise RuntimeError("flash confirmation required")
                if not IDF_EXPORT.is_file():
                    raise RuntimeError(f"ESP-IDF export not found: {IDF_EXPORT}")
                if PLAUD.busy():
                    raise RuntimeError("Finish the current capture first")
                STATE.start("FLASH", idf_command("flash", port, payload.get("id")))
                self._json(202, {"ok": True, "message": f"Flash started on {port}"})
            elif route.path == "/api/shutdown":
                if IMPORT_LOCK.locked() or STATE.snapshot()["state"] == "RUNNING" or PLAUD.busy():
                    raise RuntimeError("wait for the active build/flash job")
                self._json(200, {"ok": True, "message": "Companion stopped"})
                threading.Thread(target=self.server.shutdown, daemon=True).start()
            else:
                self._error(404, "not found")
        except Exception as exc:
            self._error(400, exc)

    def _execute_confirmed_intent(self, intent, arguments):
        arguments = core.validate_intent_arguments(intent, arguments)
        if intent == "sd_status":
            return {"message": "status loaded", "status": device_status()}
        if intent == "sync_time":
            STATE.start("TIME SYNC", time_sync_command())
            return {"message": "Time sync started"}
        if intent == "sync_music":
            STATE.start("SYNC MUSIC", pipeline_command("music"))
            return {"message": "Music sync started"}
        if intent == "sync_books":
            STATE.start("SYNC BOOKS", pipeline_command("books"))
            return {"message": "Books sync started"}
        if intent == "sync_voice":
            return self._sync_voice(delete_after=arguments["delete_after"])
        if intent == "prepare_browser_package":
            raise RuntimeError("browser package preparation is not implemented")
        raise RuntimeError(f"unsupported confirmed intent: {intent}")

    def _import_file(self, query):
        kind = query.get("kind", [""])[0]
        filename = validate_import_request(kind, query.get("filename", [""])[0])
        length = int(self.headers.get("Content-Length", "0"))
        if length <= 0 or length > MAX_IMPORT_BYTES:
            raise RuntimeError("invalid file size")
        if not IMPORT_LOCK.acquire(blocking=False):
            raise RuntimeError("another import is running")
        try:
            if STATE.snapshot()["state"] == "RUNNING":
                raise RuntimeError("Wait for active operation")
            sd = core.resolve_sd(SD_OVERRIDE)
            if not sd.is_dir():
                raise RuntimeError(f"SD is not a directory: {sd}")
            with tempfile.TemporaryDirectory(prefix="abvx-import-") as directory:
                source, remaining = Path(directory) / filename, length
                with source.open("wb") as output:
                    while remaining:
                        chunk = self.rfile.read(min(1024 * 1024, remaining))
                        if not chunk:
                            raise RuntimeError("upload ended early")
                        output.write(chunk)
                        remaining -= len(chunk)
                log = io.StringIO()
                with contextlib.redirect_stdout(log):
                    if kind == "music":
                        STATE.set_sync_pending(TRACKS, last_file=filename)
                    try:
                        with core.storage_lock():
                            source_dir = core.default_books_source(core.local_root()) if kind == "book" else core.default_music_source(core.local_root())
                            source_dir.mkdir(parents=True, exist_ok=True)
                            if kind == "music" and not core.has_mp3_sync(source):
                                raise RuntimeError("MP3 validation failed")
                            target = source_dir / filename
                            if target.exists() and core.file_sha256(target) != core.file_sha256(source):
                                raise RuntimeError("Source filename conflict; rename before importing")
                            if not target.exists():
                                core.atomic_copy(source, target)
                            mirror = core.default_sd_mirror(core.local_root())
                            section = "books" if kind == "book" else "music"
                            if kind == "book": core.sync_books_mirror(source_dir, mirror)
                            else: core.sync_music_mirror(source_dir, mirror)
                            core.deploy_mirror_to_sd(sd, mirror, section)
                    except Exception:
                        if kind == "music":
                            STATE.set_sync_fail(TRACKS, last_file=filename)
                        raise
                    if kind == "music":
                        STATE.set_sync_done(TRACKS, last_file=filename)
                self._json(200, {"ok": True, "message": log.getvalue().strip()})
        finally:
            IMPORT_LOCK.release()

    def _sync_notes(self, delete_after=False):
        if not IMPORT_LOCK.acquire(blocking=False):
            raise RuntimeError("Wait for the active file transfer")
        try:
            if STATE.snapshot()["state"] == "RUNNING":
                raise RuntimeError("Wait for the active operation")
            STATE.set_sync_pending(NOTES, last_file="pull")
            sd = core.resolve_sd(SD_OVERRIDE)
            if not sd.is_dir():
                raise RuntimeError(f"SD is not a directory: {sd}")
            with core.storage_lock():
                core.pull_notes(sd, BACKUP_NOTES, delete_after=delete_after)
            STATE.set_sync_done(NOTES, last_file="pull")
            self._json(200, {"ok": True, "message": "notes sync complete"})
        except Exception as exc:
            STATE.set_sync_fail(NOTES, last_file="pull", last_error=str(exc))
            raise
        finally:
            IMPORT_LOCK.release()

    def _sync_voice(self, delete_after=False):
        if delete_after is not False:
            raise RuntimeError("Internal Voice originals are retained; deletion is device-only")
        STATE.start("OFFLOAD VOICE", voice_command("offload"))
        return {"message": "Verified internal Voice offload started; connect Mac to Cardputer Transfer Wi-Fi"}

    def log_message(self, format_string, *args):
        return


def main():
    global SD_OVERRIDE
    parser = argparse.ArgumentParser(description="ABVx Mac Companion local UI")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--no-open", action="store_true")
    parser.add_argument("--sd", default=os.environ.get("ABVX_SD_ROOT"), help="explicit SD root; ABVX_SD_ROOT also supports a native-app demo fixture")
    args = parser.parse_args()
    SD_OVERRIDE = args.sd
    if not UI_FILE.is_file():
        raise SystemExit(f"ERROR: UI file missing: {UI_FILE}")
    ensure_backup_catalog()
    save_sync_state(STATE.sync)
    server = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    url = f"http://127.0.0.1:{args.port}"
    print(f"ABVx Companion: {url}\nPress Ctrl+C to stop.")
    if not args.no_open:
        threading.Timer(0.4, lambda: webbrowser.open(url)).start()
    # The Mac wrapper terminates this service on quit. Run the normal cleanup
    # path so the virtual board and bridge do not outlive their owner.
    signal.signal(signal.SIGTERM, lambda *_: threading.Thread(target=server.shutdown, daemon=True).start())
    try:
        server.serve_forever(poll_interval=0.25)
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
        PLAUD.close()


if __name__ == "__main__":
    main()
