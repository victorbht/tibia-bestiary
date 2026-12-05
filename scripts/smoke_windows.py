"""Check the actual packaged executable using disposable user data."""
import json
import os
from pathlib import Path
import queue
import subprocess
import tempfile
import threading
import time
from urllib.request import Request, urlopen


with tempfile.TemporaryDirectory() as temp:
    process = subprocess.Popen(
        [str(Path("dist/TibiaBestiary/TibiaBestiary.exe").resolve())],
        env={**os.environ, "LOCALAPPDATA": temp, "BESTIARY_NO_BROWSER": "1"},
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace",
    )
    lines = queue.Queue()

    def read_output():
        for line in process.stdout:
            lines.put(line)

    threading.Thread(target=read_output, daemon=True).start()
    try:
        deadline = time.monotonic() + 90
        address = None
        while time.monotonic() < deadline:
            try:
                line = lines.get(timeout=1)
                print(line.strip())
                if line.startswith("Tibia Bestiary: "):
                    address = line.strip().split("Tibia Bestiary: ")[1]
                    break
            except queue.Empty:
                if process.poll() is not None:
                    raise RuntimeError("Packaged application exited before startup")
        assert address, "Startup timeout"
        for attempt in range(100):
            try:
                with urlopen(address + "/health", timeout=2) as response:
                    assert response.status == 200
                break
            except OSError:
                time.sleep(0.2)
        else:
            raise RuntimeError("Health check failed")
        def get(path):
            with urlopen(address + path, timeout=10) as response:
                return json.load(response)
        assert get("/world-map")["mapped_spots"] >= 35
        assert get("/characters") == []
        assert len(get("/creatures")) > 800
        assert len(get("/bosses")) > 300
        with urlopen(address + "/", timeout=5) as response:
            assert b'root' in response.read()
        payload = json.dumps({"name": "Windows Smoke Test"}).encode()
        with urlopen(Request(address + "/characters", data=payload, headers={"Content-Type": "application/json"}), timeout=10) as response:
            character_id = json.load(response)["id"]
        assert get(f"/characters/{character_id}/world-map")["weekly_ids"] == []
        assert get(f"/characters/{character_id}/hunt-analyser/daily-kills?day=2026-11-19&tz=America%2FSao_Paulo")["significant_kills"] == 0
        print("Packaged Windows executable: frontend, API, clean catalog, character creation and timezone checks passed")
    finally:
        process.terminate()
        process.communicate(timeout=15)
