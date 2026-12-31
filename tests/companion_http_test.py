"""Loopback HTTP smoke with disposable storage and no device writes."""
import importlib
import json
import os
from pathlib import Path
import sys
import tempfile
import threading
import urllib.error
import urllib.request
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
with tempfile.TemporaryDirectory() as directory:
    root = Path(directory)
    export = root / "export.sh"
    export.write_text("# synthetic SDK marker\n")
    with patch.dict(os.environ, {"ABVX_PROJECT_ROOT": str(root),
                                 "ABVX_BACKUP_ROOT": str(root / "backup"),
                                 "ABVX_IDF_EXPORT": str(export),
                                 "ABVX_INTENT_ADAPTER": "rule_based",
                                 "CARDPUTER_LOCAL_MODEL_URL": "http://127.0.0.1:1"}):
        app = importlib.import_module("abvx_companion_app")
        app.usb_ports = lambda: []
        app.SD_OVERRIDE = str(root / "absent")
        app.ensure_backup_catalog()
        server = app.ThreadingHTTPServer(("127.0.0.1", 0), app.Handler)
        worker = threading.Thread(target=server.serve_forever, daemon=True)
        worker.start()
        base = "http://127.0.0.1:" + str(server.server_address[1])

        def request(path, body=None, token=None, host=None):
            headers = {"Content-Type": "application/json"}
            if token:
                headers["X-ABVX-Token"] = token
            if host:
                headers["Host"] = host
            req = urllib.request.Request(base + path, data=body, headers=headers)
            try:
                response = urllib.request.urlopen(req, timeout=5)
            except urllib.error.HTTPError as error:
                response = error
            with response:
                return response.code, response.read()

        try:
            status, html = request("/")
            assert status == 200 and b"simpleCompanion" in html and b"__ABVX_TOKEN__" not in html
            assert b'openBoard' in html and b'/deck.css' in html
            assert request("/deck.css")[0] == 200
            code, page = request("/emulator/")
            assert code == 200 and b'__ABVX_TOKEN__' not in page and b'/studio/device.js' in page
            assert b'virtualSD' in html
            assert request("/api/virtual-sd", b"{}")[0] == 403
            assert request("/api/virtual-sd", b"{}", token=app.STATE.token)[0] == 400
            base_api = "/api/plaud/cardputer/"
            assert request(base_api+"info")[0] == 403
            assert request(base_api+"start", b"{}")[0] == 403
            assert request(base_api+"stop", b"{}")[0] == 403
            code, payload = request(base_api+"info", token=app.STATE.token)
            assert code==200 and not json.loads(payload)["owned"]
            assert app.PLAUD.process is None
            status, data = request("/api/status")
            data = json.loads(data)
            assert status == 200 and not data["ready_import"] and not data["ready_build"]
            assert data["idf_ready"] and not data["project_ready"]
            sd = root / "sd"
            (sd / "music").mkdir(parents=True)
            (sd / "books").mkdir()
            (sd / "music/M001.MP3").write_bytes(b"ID3\0\xff\xfb\x90\0" + b"\0" * 128)
            (sd / "books/B0001.TXT").write_text("A synthetic book.\n")
            app.SD_OVERRIDE = str(sd)
            _, data = request("/api/status")
            data = json.loads(data)
            assert data["ready_import"] and data["sd"]["music"] == 1 and data["sd"]["books"] == 1
            assert request("/api/wifi/music",b"{}")[0]==403
            with patch.object(app.core, "DEFAULT_LOCAL_ROOT", root):
                source = root / "Music Source"
                source.mkdir(exist_ok=True)
                (source / "Chosen.mp3").write_bytes(b"\xff\xfb" + bytes(100))
                status, payload = request("/api/wifi/music",b"{}",app.STATE.token)
                assert status==200 and json.loads(payload)["tracks"][0]["title"]=="Chosen"
                assert str(root).encode() not in payload
                assert request("/api/wifi/music", b'{"path":"/"}', app.STATE.token)[0]==400
            assert request("/api/wifi/link",b"{}")[0]==403
            assert request("/api/wifi/preview",b"{}")[0]==403
            for endpoint in ("/api/wifi/apply","/api/wifi/ota","/api/firmware/test","/api/firmware/accept","/api/flash"):
                assert request(endpoint, b"{}")[0] == 403
                assert request(endpoint, b"{}",app.STATE.token)[0] == 400
            assert request("/api/build", b"{}")[0] == 403
            assert request("/api/build", b"{}", "wrong-token")[0] == 403
            status, data = request("/api/build", b"{}", app.STATE.token)
            assert status == 400 and b"full Pocket OS checkout" in data
            assert request("/api/status", host="untrusted.example")[0] == 403
            assert app.STATE.snapshot()["state"] != "RUNNING"
            # A synchronous file import owns this lock while reading/copying.
            # The native Mac window uses this HTTP state to decide if it may quit.
            with app.IMPORT_LOCK:
                _, data = request("/api/status")
                busy = json.loads(data)
                assert busy["job"]["state"] == "RUNNING", "active import incorrectly appears idle"
                assert not busy["ready_import"] and not busy["ready_build"]
                assert request("/api/shutdown", b"{}", app.STATE.token)[0] == 400
                try:
                    app.STATE.start("BLOCKED", [sys.executable, "-c", "pass"])
                except RuntimeError:
                    pass
                else:
                    raise AssertionError("job started while a file import owned storage")
            assert json.loads(request("/api/status")[1])["job"]["state"] != "RUNNING"
        finally:
            server.shutdown()
            server.server_close()
            worker.join(timeout=5)
print("Companion HTTP smoke: PASS (UI, SD readiness, kit build guard, host/token checks)")
